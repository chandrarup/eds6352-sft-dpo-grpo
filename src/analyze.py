"""Collect every study output into tables (study/report/results.json + results.md + figures).

Sections run only when their inputs exist, so this can be re-run as the study progresses.
python -m src.analyze
"""
import json
import math
from collections import defaultdict
from itertools import combinations
from pathlib import Path

import numpy as np
from scipy.stats import binomtest
from sklearn.metrics import cohen_kappa_score, confusion_matrix
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.proportion import proportion_confint

from src.arith_check import score as arith_score
from src.common import ROOT

STUDY = ROOT / "study"
EVAL, REPORT = STUDY / "eval", STUDY / "report"
REPORT.mkdir(parents=True, exist_ok=True)
DATASETS = ["gsm8k", "svamp", "asdiv"]
METHODS = ["sft", "dpo", "grpo"]
SEEDS = [1, 2, 3]
GRADERS = ["sai", "ashrith", "chandra"]
OUT = {}
MD = []


def pct(x):
    return "n/a" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{100 * x:.1f}"


def mean_sd(xs):
    xs = [x for x in xs if x is not None]
    if not xs:
        return None, None
    return float(np.mean(xs)), float(np.std(xs, ddof=1)) if len(xs) > 1 else 0.0


def preds(system, ds):
    f = EVAL / system / f"{ds}_predictions.jsonl"
    return [json.loads(l) for l in open(f, encoding="utf-8")] if f.exists() else None


def mcnemar(base, other):
    b = sum(1 for x, y in zip(base, other) if x["correct"] and not y["correct"])
    c = sum(1 for x, y in zip(base, other) if not x["correct"] and y["correct"])
    p = binomtest(min(b, c), b + c, 0.5).pvalue if b + c else 1.0
    return {"fixed": c, "broke": b, "p": p}


def wilson(k, n):
    if n == 0:
        return None, None
    lo, hi = proportion_confint(k, n, method="wilson")
    return float(lo), float(hi)


# --------------------------------------------------------------------------- 1. accuracy, format, length
systems = ["baseline"] + [f"{m}_s{s}" for m in METHODS for s in SEEDS]
present = [s for s in systems if (EVAL / s / "summary.json").exists()]
summ = {s: json.loads((EVAL / s / "summary.json").read_text()) for s in present}
acc = {"per_system": {s: {ds: summ[s].get(ds) for ds in DATASETS} for s in present}, "per_method": {}}
MD.append("## Final-answer accuracy (%), mean ± SD over seeds\n")
MD.append("| System | " + " | ".join(DATASETS) + " | Format (GSM8K) | Tokens (GSM8K) | Seeds |")
MD.append("|---" * (len(DATASETS) + 4) + "|")
for m in ["baseline"] + METHODS:
    runs = ["baseline"] if m == "baseline" else [f"{m}_s{s}" for s in SEEDS if f"{m}_s{s}" in summ]
    if not runs:
        continue
    row, rec = [], {}
    for ds in DATASETS:
        mu, sd = mean_sd([summ[r][ds]["accuracy"] for r in runs if ds in summ[r]])
        rec[ds] = {"mean": mu, "sd": sd}
        row.append(f"{pct(mu)}" + (f" ± {100 * sd:.1f}" if m != "baseline" and sd is not None else ""))
    fmt, _ = mean_sd([summ[r]["gsm8k"]["format_rate"] for r in runs if "gsm8k" in summ[r]])
    tok, _ = mean_sd([summ[r]["gsm8k"]["mean_tokens"] for r in runs if "gsm8k" in summ[r]])
    rec.update({"format_rate": fmt, "mean_tokens": tok, "seeds": len(runs)})
    acc["per_method"][m] = rec
    MD.append(f"| {m} | " + " | ".join(row) + f" | {pct(fmt)} | {tok:.0f} | {len(runs)} |")

# McNemar per seed vs baseline, Holm across the 3 methods within each seed and dataset
tests = []
for ds in DATASETS:
    base = preds("baseline", ds)
    if not base:
        continue
    for s in SEEDS:
        group = []
        for m in METHODS:
            other = preds(f"{m}_s{s}", ds)
            if other:
                group.append({"dataset": ds, "seed": s, "method": m, **mcnemar(base, other)})
        if group:
            adj = multipletests([g["p"] for g in group], method="holm")[1]
            for g, pa in zip(group, adj):
                g["p_holm"] = float(pa)
            tests += group
acc["mcnemar_vs_baseline"] = tests
OUT["accuracy"] = acc
if tests:
    MD.append("\n## Paired McNemar tests vs baseline (Holm-adjusted across methods)\n")
    MD.append("| Dataset | Seed | Method | Fixed | Broke | p | p (Holm) |\n|---|---|---|---|---|---|---|")
    for t in tests:
        MD.append(f"| {t['dataset']} | {t['seed']} | {t['method']} | {t['fixed']} | {t['broke']} | {t['p']:.3g} | {t['p_holm']:.3g} |")

# --------------------------------------------------------------------------- 2. efficiency
eff = {}
for m in METHODS:
    stats = [json.loads((STUDY / "ckpt" / f"{m}_s{s}" / "train_stats.json").read_text())
             for s in SEEDS if (STUDY / "ckpt" / f"{m}_s{s}" / "train_stats.json").exists()]
    if stats:
        t, tsd = mean_sd([x["train_seconds"] / 60 for x in stats])
        g, gsd = mean_sd([x["peak_gpu_reserved_gb"] for x in stats])
        eff[m] = {"train_minutes": t, "train_minutes_sd": tsd, "peak_gpu_gb": g, "peak_gpu_gb_sd": gsd, "runs": len(stats)}
if eff:
    OUT["efficiency"] = eff
    MD.append("\n## Training cost (one RTX PRO 6000 Max-Q)\n\n| Method | Train time (min) | Peak GPU memory reserved (GB) | Runs |\n|---|---|---|---|")
    for m, e in eff.items():
        MD.append(f"| {m} | {e['train_minutes']:.1f} ± {e['train_minutes_sd']:.1f} | {e['peak_gpu_gb']:.1f} | {e['runs']} |")
dpo_stats = ROOT / "data" / "study_dpo" / "dpo_stats.json"
if dpo_stats.exists():
    OUT["dpo_data"] = json.loads(dpo_stats.read_text())
OUT["grpo_groups"] = {f"s{s}": json.loads((STUDY / "ckpt" / f"grpo_s{s}" / "group_stats.json").read_text())
                      for s in SEEDS if (STUDY / "ckpt" / f"grpo_s{s}" / "group_stats.json").exists()}
if (STUDY / "sft_sweep.json").exists():
    OUT["sft_sweep"] = json.loads((STUDY / "sft_sweep.json").read_text())
    MD.append("\n## SFT sweep (GSM8K validation accuracy, seed 1)\n\n| Learning rate | Epochs | Val. accuracy |\n|---|---|---|")
    for r in OUT["sft_sweep"]["runs"]:
        MD.append(f"| {r['lr']:g} | {r['epochs']} | {pct(r['val_accuracy'])} |")

# --------------------------------------------------------------------------- 3. arithmetic checker
arith = arith_score(present, EVAL, STUDY / "arith")
OUT["arithmetic"] = {"per_system": arith}
if (STUDY / "arith" / "validation.json").exists():
    OUT["arithmetic"]["validation"] = json.loads((STUDY / "arith" / "validation.json").read_text())
MD.append("\n## Arithmetic step checker (mean over seeds)\n")
MD.append("| System | Dataset | Step accuracy | Steps / response | Responses with an arithmetic error | Correct answers with an arithmetic error |\n|---|---|---|---|---|---|")
for m in ["baseline"] + METHODS:
    runs = ["baseline"] if m == "baseline" else [f"{m}_s{s}" for s in SEEDS]
    for ds in DATASETS:
        rs = [arith[r][ds] for r in runs if r in arith and ds in arith[r]]
        if not rs:
            continue
        sa = mean_sd([r["step_accuracy"] for r in rs])[0]
        sp = mean_sd([r["steps_per_response"] for r in rs])[0]
        we = mean_sd([r["responses_with_arith_error"] for r in rs])[0]
        ce = mean_sd([r["correct_answer_with_arith_error"] for r in rs])[0]
        MD.append(f"| {m} | {ds} | {pct(sa)} | {sp:.1f} | {pct(we)} | {pct(ce)} |")

# --------------------------------------------------------------------------- 4. human audit
key_f, grades_f = STUDY / "audit" / "key.json", STUDY / "audit" / "db_export.json"
consensus = {}
if key_f.exists() and grades_f.exists():
    key = json.loads(key_f.read_text())
    exp = json.loads(grades_f.read_text())
    grades = defaultdict(dict)  # item -> grader -> doc
    for d in exp.get("grades", []):
        grades[d["item"]][d["grader"]] = d
    adjud = {d["item"]: d for d in exp.get("adjudications", [])}
    audit_ids = [i for i, k in key.items() if k["kind"] == "audit"]
    pairs = defaultdict(lambda: ([], []))
    both = 0
    for i in audit_ids:
        g1, g2 = key[i]["graders"]
        if g1 in grades[i] and g2 in grades[i]:
            both += 1
            a, b = grades[i][g1]["score"], grades[i][g2]["score"]
            pairs[(g1, g2)][0].append(a)
            pairs[(g1, g2)][1].append(b)
            if a == b:
                consensus[i] = a
            elif i in adjud:
                consensus[i] = adjud[i]["score"]
    agree = {}
    all_a, all_b = [], []
    for (g1, g2), (xa, xb) in pairs.items():
        all_a += xa
        all_b += xb
        agree[f"{g1}+{g2}"] = {"n": len(xa), "percent_agreement": float(np.mean(np.array(xa) == np.array(xb))),
                               "weighted_kappa": float(cohen_kappa_score(xa, xb, weights="quadratic")) if len(set(xa + xb)) > 1 else None,
                               "binary_kappa_flawed": float(cohen_kappa_score([x < 2 for x in xa], [x < 2 for x in xb])) if len(set(xa + xb)) > 1 else None}
    if all_a:
        agree["pooled"] = {"n": len(all_a), "percent_agreement": float(np.mean(np.array(all_a) == np.array(all_b))),
                           "weighted_kappa": float(cohen_kappa_score(all_a, all_b, weights="quadratic"))}
        try:
            import krippendorff
            matrix = np.full((3, len(audit_ids)), np.nan)
            for j, i in enumerate(audit_ids):
                for gi, g in enumerate(GRADERS):
                    if g in grades[i]:
                        matrix[gi, j] = grades[i][g]["score"]
            agree["krippendorff_alpha_ordinal"] = float(krippendorff.alpha(reliability_data=matrix, level_of_measurement="ordinal"))
        except Exception as e:  # noqa: BLE001
            agree["krippendorff_alpha_ordinal"] = f"not computed: {e}"
    per_sys = {}
    for sysname in sorted({key[i]["system"] for i in audit_ids}):
        ids = [i for i in audit_ids if key[i]["system"] == sysname and i in consensus]
        corr = [i for i in ids if key[i]["correct"]]
        flawed = sum(consensus[i] < 2 for i in corr)
        lo, hi = wilson(flawed, len(corr))
        per_sys[sysname] = {"graded": len(ids), "correct_answer_items": len(corr), "flawed_among_correct": flawed,
                            "flawed_rate": flawed / len(corr) if corr else None, "ci95": [lo, hi],
                            "score_counts": {s: sum(consensus[i] == s for i in ids) for s in (0, 1, 2)}}
    calib = {i: grades[i] for i, k in key.items() if k["kind"] == "calib" and grades[i]}
    OUT["human_audit"] = {"items_with_both_grades": both, "audit_items": len(audit_ids), "consensus_items": len(consensus),
                          "agreement": agree, "per_system": per_sys, "calibration_items_graded": len(calib),
                          "calc_checks": exp.get("calcchecks", [])}
    MD.append(f"\n## Human reasoning audit ({len(consensus)} of {len(audit_ids)} items with a consensus grade)\n")
    MD.append("| System | Correct-answer items | Flawed reasoning among correct (%) | 95% CI |\n|---|---|---|---|")
    for s, r in per_sys.items():
        MD.append(f"| {s} | {r['correct_answer_items']} | {pct(r['flawed_rate'])} | {pct(r['ci95'][0])}–{pct(r['ci95'][1])} |")
    MD.append("\n| Grader pair | n | Agreement (%) | Weighted κ |\n|---|---|---|---|")
    for k, v in agree.items():
        if isinstance(v, dict):
            MD.append(f"| {k} | {v['n']} | {pct(v['percent_agreement'])} | {v['weighted_kappa'] if v['weighted_kappa'] is None else round(v['weighted_kappa'], 3)} |")
    cc = exp.get("calcchecks", [])
    if cc:
        k_items = {i: k for i, k in key.items() if k["kind"] == "calc"}
        page = json.loads((STUDY / "audit" / "calc_extracted.json").read_text()) if (STUDY / "audit" / "calc_extracted.json").exists() else {}
        found = sum(len(page.get(c["item"], [])) - len(c.get("notCalculations", [])) for c in cc)
        missed = sum(c["missed"] for c in cc)
        false = sum(len(c.get("notCalculations", [])) for c in cc)
        OUT["arithmetic"]["hand_coverage"] = {"responses": len(cc), "found_true": found, "missed": missed,
                                              "false_extractions": false,
                                              "recall": found / (found + missed) if found + missed else None,
                                              "precision": found / (found + false) if found + false else None}

# --------------------------------------------------------------------------- 5. LLM judge
judge = {}
for model_dir in (STUDY / "judge").glob("*") if (STUDY / "judge").exists() else []:
    res = {}
    for f in model_dir.glob("*/results.jsonl"):
        for l in open(f, encoding="utf-8"):
            r = json.loads(l)
            res[r["id"]] = r
    if not res:
        continue
    jm = {"n_results": len(res)}
    cost = sum(r["usage"]["input_tokens"] for r in res.values()), sum(r["usage"]["output_tokens"] for r in res.values())
    jm["tokens"] = {"input": cost[0], "output": cost[1]}
    if consensus:
        ids = [i for i in consensus if i in res and "score" in res[i]["verdict"]]
        h = [consensus[i] for i in ids]
        j = [res[i]["verdict"]["score"] for i in ids]
        if ids:
            jm["agreement_vs_human"] = {
                "n": len(ids), "percent_agreement": float(np.mean(np.array(h) == np.array(j))),
                "weighted_kappa": float(cohen_kappa_score(h, j, weights="quadratic")),
                "confusion_matrix_rows_human_cols_judge": confusion_matrix(h, j, labels=[0, 1, 2]).tolist(),
                "flawed_precision": float(np.mean([x < 2 for x, y in zip(h, j) if y < 2])) if any(y < 2 for y in j) else None,
                "flawed_recall": float(np.mean([y < 2 for x, y in zip(h, j) if x < 2])) if any(x < 2 for x in h) else None,
            }
    per = {}
    for s in present:
        for ds in DATASETS:
            rows = preds(s, ds) or []
            got = [(r, res.get(f"{s}__{r['id']}")) for r in rows]
            got = [(r, v["verdict"]) for r, v in got if v and "score" in v["verdict"]]
            if not got:
                continue
            valid = [v["score"] == 2 for _, v in got]
            corr = [(r, v) for r, v in got if r["correct"]]
            per.setdefault(s, {})[ds] = {
                "n": len(got), "valid_reasoning_rate": float(np.mean(valid)),
                "correct_and_valid_accuracy": float(np.mean([r["correct"] and v["score"] == 2 for r, v in got])),
                "flawed_among_correct": float(np.mean([v["score"] < 2 for _, v in corr])) if corr else None}
    jm["per_system"] = per
    judge[model_dir.name] = jm
if judge:
    OUT["judge"] = judge
    for name, jm in judge.items():
        a = jm.get("agreement_vs_human")
        MD.append(f"\n## LLM judge: {name}\n")
        if a:
            MD.append(f"Agreement with human consensus on {a['n']} held-out items: {pct(a['percent_agreement'])}% exact, weighted κ = {a['weighted_kappa']:.3f}.\n")
        if jm["per_system"]:
            MD.append("| System | Dataset | Valid reasoning (%) | Correct and valid accuracy (%) | Flawed among correct (%) |\n|---|---|---|---|---|")
            for s, d in jm["per_system"].items():
                for ds, v in d.items():
                    MD.append(f"| {s} | {ds} | {pct(v['valid_reasoning_rate'])} | {pct(v['correct_and_valid_accuracy'])} | {pct(v['flawed_among_correct'])} |")

(REPORT / "results.json").write_text(json.dumps(OUT, indent=2, default=float))
(REPORT / "results.md").write_text("\n".join(MD), encoding="utf-8")
print("\n".join(MD))
