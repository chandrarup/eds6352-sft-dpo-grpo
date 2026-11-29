"""Part B judge summary: python -m src.judge_summary_b [judge model, default claude-haiku-5-5]

Needs study/b_correct.json and the full judge runs in study/judge/<model>/full_<system>/results.jsonl.
"""
import collections
import json
import sys

from src.common import ROOT

R = ROOT / "study"
MODEL = sys.argv[1] if len(sys.argv) > 1 else "claude-haiku-5-5"
print("judge:", MODEL)
corr = json.load(open(R / "b_correct.json"))
tot = 0
for sysname in ("b_base", "b_sft_s1", "b_dpo_s1", "b_grpo_s1", "b2_sft_s1", "b2_dpo_s1"):
    f = R / "judge" / MODEL / f"full_{sysname}" / "results.jsonl"
    if not f.exists():
        continue
    rows = {}
    for l in open(f, encoding="utf-8"):
        r = json.loads(l); rows[r["id"]] = r
    cost = 0; tot += sum(r["usage"]["input_tokens"] + r["usage"]["output_tokens"] for r in rows.values())
    err = sum("error" in r["verdict"] for r in rows.values())
    print(f"\n{sysname}: {len(rows)} graded, {err} malformed")
    for ds in ("gsm8k", "svamp", "asdiv"):
        right = collections.Counter(); wrong = collections.Counter(); et = collections.Counter(); miss = 0
        for qid, c in corr[sysname][ds].items():
            r = rows.get(f"{sysname}__{qid}".replace("/", "_"))
            if r is None or "score" not in r["verdict"]: miss += 1; continue
            (right if c else wrong)[r["verdict"]["score"]] += 1
            if not c: et[r["verdict"].get("error_type")] += 1
        nr, nw = sum(right.values()), sum(wrong.values())
        n = nr + nw
        print(f"  {ds:6} n={n} miss={miss} | valid reasoning (score 2) {100*(right[2]+wrong[2])/n:.1f}% | right answer n={nr}: s2 {100*right[2]/nr:.1f} s1 {100*right[1]/nr:.1f} s0 {100*right[0]/nr:.1f} | wrong answer n={nw}: s2 {100*wrong[2]/nw:.1f} s1 {100*wrong[1]/nw:.1f} s0 {100*wrong[0]/nw:.1f} | top errors {et.most_common(3)}")
print("total tokens (input + output)", tot)
