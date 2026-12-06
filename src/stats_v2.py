"""Report statistics with the corrected answer reader (extract_answer_v2): exact-match solve rate per system,
pooled over the three test sets, and exact McNemar tests of each run against the base model.

python -m src.stats_v2            -> prints the tables, writes study/report/stats_v2.json

No model is run: every saved answer in study/eval/<system>/<set>_predictions.jsonl is read again with the
corrected reader. These are the numbers in Tables 3 and 4 of the report.
"""
import json
from statistics import mean

from scipy.stats import binomtest

from src.common import ROOT, extract_answer_v2, is_correct, truncate_completion

EVAL = ROOT / "study" / "eval"
SETS = ["gsm8k", "svamp", "asdiv"]
GROUPS = {
    "Base": ["b_base"],
    "SFT (reference solutions)": ["b_sft_s1", "b_sft_s2", "b_sft_s3"],
    "SFT (own right answers)": ["b2_sft_s1", "b2_sft_s2", "b2_sft_s3"],
    "DPO": ["b_dpo_s1", "b_dpo_s2", "b_dpo_s3"],
    "DPO (all pairs + NLL)": ["b2_dpo_s1", "b2_dpo_s2", "b2_dpo_s3"],
    "DPO (fresh pairs)": ["b3_dpo_fresh"],
    "DPO from SFT + NLL": ["b4_sftdpo_nll"],
    "GRPO": ["b_grpo_s1", "b_grpo_s2", "b_grpo_s3"],
    "GRPO (random score)": ["b_grpo_random"],
    "GRPO after SFT": ["b_sftgrpo_s1"],
}


def load(run, ds):
    p = EVAL / run / f"{ds}_predictions.jsonl"
    if not p.exists():
        return None
    out = {}
    for line in open(p, encoding="utf-8"):
        r = json.loads(line)
        out[r["id"]] = is_correct(extract_answer_v2(truncate_completion(r["completion"])), r["gold"])
    return out


def mcnemar(base, other):
    lost = sum(base[i] and not other[i] for i in base)
    gained = sum(other[i] and not base[i] for i in base)
    return lost, gained, (binomtest(min(lost, gained), lost + gained, 0.5).pvalue if lost + gained else 1.0)


def fmt_p(p):
    return "<.001" if p < 0.001 else f"{p:.3f}"


base = {ds: load("b_base", ds) for ds in SETS}
if any(v is None for v in base.values()):
    raise SystemExit("no base-model predictions in study/eval/b_base; run the evaluation stage first")
result = {}
print(f"{'system':28s} {'GSM8K':>6s} {'SVAMP':>6s} {'ASDiv':>6s} {'Pooled':>7s}  runs  McNemar p vs base (per run)")
for group, runs in GROUPS.items():
    per_run = []
    for run in runs:
        preds = {ds: load(run, ds) for ds in SETS}
        if any(v is None or len(v) != len(base[ds]) for ds, v in preds.items()):
            continue
        rates = {ds: 100 * sum(preds[ds].values()) / len(preds[ds]) for ds in SETS}
        n_all = sum(len(preds[ds]) for ds in SETS)
        rates["pooled"] = 100 * sum(sum(preds[ds].values()) for ds in SETS) / n_all
        tests = {ds: mcnemar(base[ds], preds[ds]) for ds in SETS} if run != "b_base" else {}
        per_run.append({"run": run, "rates": rates, "mcnemar": tests})
    if not per_run:
        continue
    m = {k: mean(r["rates"][k] for r in per_run) for k in SETS + ["pooled"]}
    result[group] = {"mean": m, "runs": per_run}
    ps = "  ".join(ds + " " + "/".join(fmt_p(r["mcnemar"][ds][2]) for r in per_run)
                   for ds in SETS) if per_run[0]["mcnemar"] else ""
    print(f"{group:28s} {m['gsm8k']:6.1f} {m['svamp']:6.1f} {m['asdiv']:6.1f} {m['pooled']:7.1f}  {len(per_run):4d}  {ps}")

dest = ROOT / "study" / "report" / "stats_v2.json"
dest.parent.mkdir(parents=True, exist_ok=True)
dest.write_text(json.dumps(result, indent=1), encoding="utf-8")
print("wrote", dest)
