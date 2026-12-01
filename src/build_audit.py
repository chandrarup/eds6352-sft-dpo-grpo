"""Draw the blinded human-audit sample and build the grading page.

Per system (one pre-chosen seed per method + the baseline):
  audit  : 25 correct-answer responses per test set (75) + 25 incorrect (9 GSM8K, 8 SVAMP, 8 ASDiv)
  calib  : 10 GSM8K-validation responses (6 correct, 4 incorrect) to tune the LLM-judge prompt
  calc   : 10 GSM8K-test responses (not in the audit) for the arithmetic checker's hand coverage check
Audit items rotate across the pairs (Sai+Ashrith, Ashrith+Chandra, Sai+Chandra); the third member adjudicates.
The system behind each item is written only to study/audit/key.json, never into the page.

python -m src.build_audit
Part B (50 correct + 25 incorrect per system, 300 items, no extras):
python -m src.build_audit --systems b_base b_sft_s1 b_dpo_s1 b_grpo_s1 --correct 17,17,16 --wrong 9,8,8 \
    --audit_only --out study/audit_b --seed 2027 --title "Team 11 Reasoning Audit B"
"""
import argparse
import json
import random
from pathlib import Path

from src.arith_check import extract_steps
from src.common import ROOT
from src.steps import split_steps

GRADERS = [{"key": "sai", "name": "Sai Shreya Reddy Pasam"}, {"key": "ashrith", "name": "Ashrith Vadde"},
           {"key": "chandra", "name": "Chandra Rup Daka"}]
PAIRS = [(("sai", "ashrith"), "chandra"), (("ashrith", "chandra"), "sai"), (("sai", "chandra"), "ashrith")]
AUDIT_CORRECT = {"gsm8k": 25, "svamp": 25, "asdiv": 25}
AUDIT_WRONG = {"gsm8k": 9, "svamp": 8, "asdiv": 8}

p = argparse.ArgumentParser()
p.add_argument("--systems", nargs="+", default=["baseline", "sft_s1", "dpo_s1", "grpo_s1"])
p.add_argument("--out", default=str(ROOT / "study" / "audit"))
p.add_argument("--seed", type=int, default=2026)
p.add_argument("--correct", default=None, help="correct items per system for gsm8k,svamp,asdiv, e.g. 17,17,16")
p.add_argument("--wrong", default=None, help="incorrect items per system for gsm8k,svamp,asdiv")
p.add_argument("--title", default=None, help="page title, to tell the Part A and Part B pages apart")
p.add_argument("--audit_only", action="store_true", help="no judge-calibration or arithmetic-check items")
p.add_argument("--exclude_key", default=None, help="key.json of an earlier audit; its responses are not drawn again")
p.add_argument("--no_calib", action="store_true", help="skip judge-calibration items but keep the arithmetic-check items")
args = p.parse_args()

for arg, table in ((args.correct, AUDIT_CORRECT), (args.wrong, AUDIT_WRONG)):
    if arg:
        table.update(zip(("gsm8k", "svamp", "asdiv"), map(int, arg.split(","))))
rng = random.Random(args.seed)
EVAL = ROOT / "study" / "eval"


def load(system, ds):
    return [json.loads(l) for l in open(EVAL / system / f"{ds}_predictions.jsonl", encoding="utf-8")]


def fmt_gold(g):
    return str(int(g)) if float(g).is_integer() else str(g)


def make(row, kind):
    return {"kind": kind, "q": row["question"], "gold": fmt_gold(row["gold"]), "ref": row["reference"],
            "steps": split_steps(row["completion"])}


items, key = [], {}
seen = set()
if args.exclude_key:
    seen = {(v["system"], v["source_id"]) for v in json.loads(Path(args.exclude_key).read_text()).values()}
for system in args.systems:
    used = {sid for sy, sid in seen if sy == system}
    for ds in ("gsm8k", "svamp", "asdiv"):
        rows = [r for r in load(system, ds) if r["id"] not in used]
        good = [r for r in rows if r["correct"]]
        bad = [r for r in rows if not r["correct"]]
        for pool, n in ((good, AUDIT_CORRECT[ds]), (bad, AUDIT_WRONG[ds])):
            for r in rng.sample(pool, min(n, len(pool))):
                used.add(r["id"])
                items.append((make(r, "audit"), {"system": system, "dataset": ds, "source_id": r["id"],
                                                 "correct": r["correct"], "pred": r["pred"]}))
    if args.audit_only:
        continue
    val = load(system, "gsm8k_val")
    for pool, n in (([r for r in val if r["correct"]], 0 if args.no_calib else 6),
                    ([r for r in val if not r["correct"]], 0 if args.no_calib else 4)):
        for r in rng.sample(pool, min(n, len(pool))):
            items.append((make(r, "calib"), {"system": system, "dataset": "gsm8k_val", "source_id": r["id"],
                                             "correct": r["correct"], "pred": r["pred"]}))
    test = [r for r in load(system, "gsm8k") if r["id"] not in used]
    for r in rng.sample(test, 10):
        it = make(r, "calc")
        it["extracted"] = [{"expr": s["expr"], "result": s["result"], "correct": s["correct"]}
                           for s in extract_steps(r["completion"])]
        items.append((it, {"system": system, "dataset": "gsm8k", "source_id": r["id"], "correct": r["correct"],
                           "pred": r["pred"]}))

rng.shuffle(items)
counters = {"audit": 0, "calib": 0, "calc": 0}
prefix = {"audit": "A", "calib": "C", "calc": "K"}
page_items = []
for it, meta in items:
    k = it["kind"]
    idx = counters[k]
    counters[k] += 1
    it["id"] = f"{prefix[k]}{idx + 1:03d}"
    if k == "audit":
        pair, adj = PAIRS[idx % 3]
        it["graders"], it["adjudicator"] = list(pair), adj
    elif k == "calib":
        it["graders"] = [GRADERS[idx % 3]["key"]]
    else:
        it["graders"] = ["sai"]
    key[it["id"]] = {**meta, "kind": k, "graders": it["graders"], "adjudicator": it.get("adjudicator")}
    page_items.append(it)

order = {"audit": 0, "calib": 1, "calc": 2}
page_items.sort(key=lambda it: (order[it["kind"]], it["id"]))
out = Path(args.out)
out.mkdir(parents=True, exist_ok=True)
(out / "key.json").write_text(json.dumps(key, indent=1))
(out / "calc_extracted.json").write_text(json.dumps({it["id"]: it["extracted"] for it in page_items
                                                     if it["kind"] == "calc"}, indent=1))
data = json.dumps({"graders": GRADERS, "items": page_items}, ensure_ascii=False).replace("</", "<\\/")
html = (ROOT / "src" / "audit_page" / "template.html").read_text(encoding="utf-8").replace("/*__DATA__*/", data)
if args.title:
    html = html.replace("Team 11 Reasoning Audit", args.title)
(out / "audit_page.html").write_text(html, encoding="utf-8")
print(counters, f"page {len(html) / 1e6:.2f} MB ->", out / "audit_page.html")
