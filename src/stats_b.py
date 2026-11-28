"""Part B statistics: solve rate per system and exact McNemar tests against the base model.

python -m src.stats_b            -> prints the tables, writes study/b_stats.json

The full prediction files (study/eval/b_*/*_predictions.jsonl) are too large for git, so the first run
also writes study/b_correct.json: for every system and test set, the question ids and a 0/1 correct flag.
When the prediction files are absent, the statistics are recomputed from that compact file.
"""
import json
from statistics import mean, stdev

from scipy.stats import binomtest

from src.common import ROOT

EVAL = ROOT / "study" / "eval"
COMPACT = ROOT / "study" / "b_correct.json"
SETS = ["gsm8k", "svamp", "asdiv"]
SYSTEMS = ["b_base"] + [f"b_{m}_s{s}" for m in ("sft", "dpo", "grpo") for s in (1, 2, 3)] + [
    f"b2_{m}_s{s}" for m in ("sft", "dpo") for s in (1, 2, 3)] + [
    "b_grpo_random", "b_grpo_pilot_lr1e-6", "b_grpo_pilot_lr3e-6"]

compact = json.loads(COMPACT.read_text()) if COMPACT.exists() else {}
for name in SYSTEMS:
    for ds in SETS:
        p = EVAL / name / f"{ds}_predictions.jsonl"
        if p.exists():
            rows = [json.loads(line) for line in open(p, encoding="utf-8")]
            compact.setdefault(name, {})[ds] = {str(r["id"]): int(bool(r["correct"])) for r in rows}
COMPACT.write_text(json.dumps(compact, separators=(",", ":")))


def mcnemar(base, other):
    lost = sum(base[i] and not other[i] for i in base)
    gained = sum(other[i] and not base[i] for i in base)
    p = binomtest(min(lost, gained), lost + gained, 0.5).pvalue if lost + gained else 1.0
    return lost, gained, p


stats = {}
for ds in SETS:
    base = compact["b_base"][ds]
    n = len(base)
    print(f"\n{ds} (n = {n}), base {100 * sum(base.values()) / n:.1f}")
    stats[ds] = {"n": n, "b_base": {"rate": 100 * sum(base.values()) / n}}
    for name in SYSTEMS[1:]:
        if ds not in compact.get(name, {}):
            continue
        other = compact[name][ds]
        lost, gained, p = mcnemar(base, other)
        rate = 100 * sum(other.values()) / n
        stats[ds][name] = {"rate": rate, "lost": lost, "gained": gained, "p": p}
        print(f"  {name:22} {rate:5.1f}  lost {lost:4}  gained {gained:4}  p = {p:.2g}")
    for m in ("b_sft", "b_dpo", "b_grpo", "b2_sft", "b2_dpo"):
        rates = [stats[ds][f"{m}_s{s}"]["rate"] for s in (1, 2, 3) if f"{m}_s{s}" in stats[ds]]
        if len(rates) == 3:
            stats[ds][f"{m}_mean"] = {"mean": mean(rates), "sd": stdev(rates)}
            print(f"  {m:22} mean {mean(rates):.1f} ± {stdev(rates):.1f}")
(ROOT / "study" / "b_stats.json").write_text(json.dumps(stats, indent=2))

# follow-up models against the first-run model of the same method and seed
print("\nfollow-up against first run (same seed)")
for ds in SETS:
    for m in ("sft", "dpo"):
        for s in (1, 2, 3):
            a, b = compact.get(f"b_{m}_s{s}", {}).get(ds), compact.get(f"b2_{m}_s{s}", {}).get(ds)
            if a and b:
                lost, gained, p = mcnemar(a, b)
                stats[ds].setdefault("b2_vs_b", {})[f"{m}_s{s}"] = {"lost": lost, "gained": gained, "p": p}
                print(f"  {ds:6} {m}_s{s}: lost {lost:4}  gained {gained:4}  p = {p:.2g}")
(ROOT / "study" / "b_stats.json").write_text(json.dumps(stats, indent=2))