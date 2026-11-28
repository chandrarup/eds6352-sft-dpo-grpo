"""Agreement between the two LLM judges (Claude Haiku 5.5 and Muse Ember) on the same answers.

python -m src.judge_agreement
"""
import collections
import json

from src.common import ROOT

R = ROOT / "study"
def load(model, d):
    return {json.loads(l)["id"]: json.loads(l)["verdict"].get("score") for l in open(R / "judge" / model / d / "results.jsonl", encoding="utf-8")}
def kappa(pairs, w=False):
    n = len(pairs); cats = [0, 1, 2]
    obs = collections.Counter(pairs); pa = collections.Counter(a for a, _ in pairs); pb = collections.Counter(b for _, b in pairs)
    wt = (lambda i, j: 1 - (i - j) ** 2 / 4) if w else (lambda i, j: float(i == j))
    po = sum(wt(i, j) * obs[(i, j)] for i in cats for j in cats) / n
    pe = sum(wt(i, j) * pa[i] * pb[j] for i in cats for j in cats) / n ** 2
    return (po - pe) / (1 - pe)
allp = []
for d in ["calib", "audit", "audit_b"] + [f"full_{s}" for s in ("b_base", "b_sft_s1", "b_dpo_s1", "b_grpo_s1")]:
    c, e = load("claude-haiku-5-5", d), load("muse-ember-1.0", d)
    pairs = [(c[i], e[i]) for i in c if i in e and c[i] is not None and e[i] is not None]
    if d.startswith("full"): allp += pairs
    print(f"{d:16} n={len(pairs)} exact agreement {100*sum(a==b for a,b in pairs)/len(pairs):.1f}%  kappa {kappa(pairs):.3f}  weighted kappa {kappa(pairs, True):.3f}")
print(f"all full         n={len(allp)} exact {100*sum(a==b for a,b in allp)/len(allp):.1f}%  kappa {kappa(allp):.3f}  weighted {kappa(allp, True):.3f}")
print("claude -> ember", sorted(collections.Counter(allp).items()))
key = json.load(open(R / "audit_b" / "key.json")); c = load("claude-haiku-5-5", "audit_b")
for sysname in ("b_base", "b_sft_s1", "b_dpo_s1", "b_grpo_s1"):
    for corr in (True, False):
        k = collections.Counter(c[i] for i, v in key.items() if v["system"] == sysname and v["correct"] == corr)
        print(f"audit_b {sysname:10} {'right' if corr else 'wrong'}: 2/1/0 = {k[2]}/{k[1]}/{k[0]}")
w = load("muse-wonder-1.0", "calib"); cc = load("claude-haiku-5-5", "calib")
print("calib claude vs wonder exact", sum(cc[i] == w[i] for i in cc) / len(cc))
