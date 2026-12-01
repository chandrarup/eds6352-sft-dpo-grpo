"""Re-score saved predictions with the corrected answer reader (extract_answer_v2). No model is run.
Usage: python -m src.rescore_v2 [val|test]"""
import json
import statistics as st
import sys
from pathlib import Path

from src.common import ROOT, extract_answer, extract_answer_v2, is_correct, truncate_completion

EVAL = ROOT / "study" / "eval"
GROUPS = {
    "base": ["b_base"],
    "sft": ["b_sft_s1", "b_sft_s2", "b_sft_s3"],
    "dpo": ["b_dpo_s1", "b_dpo_s2", "b_dpo_s3"],
    "grpo": ["b_grpo_s1", "b_grpo_s2", "b_grpo_s3"],
    "grpo_random": ["b_grpo_random"],
    "sft_own": ["b2_sft_s1", "b2_sft_s2", "b2_sft_s3"],
    "dpo_followup": ["b2_dpo_s1", "b2_dpo_s2", "b2_dpo_s3"],
}


def score_file(path: Path):
    n = old = new = gained = lost = stored = 0
    for line in open(path, encoding="utf-8"):
        r = json.loads(line)
        t = truncate_completion(r["completion"])
        a = is_correct(extract_answer(t), r["gold"])
        b = is_correct(extract_answer_v2(t), r["gold"])
        n += 1; old += a; new += b; gained += (b and not a); lost += (a and not b); stored += bool(r["correct"])
    return dict(n=n, old=100 * old / n, new=100 * new / n, gained=gained, lost=lost, stored=100 * stored / n)


def main():
    which = sys.argv[1] if len(sys.argv) > 1 else "val"
    sets = ["gsm8k_val"] if which == "val" else ["gsm8k", "svamp", "asdiv"]
    out = {}
    for g, runs in GROUPS.items():
        for ds in sets:
            rs = [score_file(EVAL / r / f"{ds}_predictions.jsonl") for r in runs if (EVAL / r / f"{ds}_predictions.jsonl").exists()]
            if not rs:
                continue
            row = dict(runs=len(rs), n=rs[0]["n"], stored=round(st.mean(x["stored"] for x in rs), 1),
                       old=round(st.mean(x["old"] for x in rs), 1), new=round(st.mean(x["new"] for x in rs), 1),
                       new_sd=round(st.stdev([x["new"] for x in rs]), 1) if len(rs) > 1 else None,
                       gained=sum(x["gained"] for x in rs), lost=sum(x["lost"] for x in rs),
                       per_run_new=[round(x["new"], 1) for x in rs])
            out[f"{g}/{ds}"] = row
            print(f"{g:13s} {ds:10s} stored {row['stored']:5.1f}  old {row['old']:5.1f}  new {row['new']:5.1f}  +{row['gained']} -{row['lost']}  {row['per_run_new']}")
    dest = ROOT / "study" / "report" / f"rescore_v2_{which}.json"
    dest.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("wrote", dest)


if __name__ == "__main__":
    main()
