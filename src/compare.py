"""Collect results/*/summary.json into a comparison table + bar chart."""
import json

import matplotlib.pyplot as plt
import pandas as pd

from src.common import ROOT

order = ["base", "sft", "dpo", "grpo"]
rows = []
for name in order:
    p = ROOT / "results" / name / "summary.json"
    if not p.exists():
        continue
    s = json.loads(p.read_text())
    for ds in ["gsm8k", "svamp", "asdiv"]:
        if ds in s:
            rows.append({"model": name, "dataset": ds, "accuracy": s[ds]["accuracy"], "format_rate": s[ds]["format_rate"]})

df = pd.DataFrame(rows)
table = df.pivot(index="model", columns="dataset", values="accuracy").reindex([m for m in order if m in set(df.model)])
print(table.map(lambda v: f"{100 * v:.1f}%").to_string())
table.to_csv(ROOT / "results" / "comparison.csv")

ax = (table * 100).plot.bar(figsize=(8, 4.5), rot=0)
ax.set_ylabel("Accuracy (%)")
ax.set_title("Qwen2.5-1.5B-Instruct: SFT vs DPO vs GRPO")
ax.set_ylim(0, 100)
ax.legend(title="dataset", loc="upper left", bbox_to_anchor=(1.0, 1.0))
for c in ax.containers:
    ax.bar_label(c, fmt="%.1f", fontsize=8)
plt.tight_layout()
plt.savefig(ROOT / "results" / "comparison.png", dpi=150)
print("saved results/comparison.csv and results/comparison.png")
