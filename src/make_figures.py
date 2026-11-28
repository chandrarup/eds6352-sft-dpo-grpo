"""Figures for the report and slides, built from study/eval summaries.

python -m src.make_figures      -> docs/figures/part_b_main.png, part_b_lr.png
"""
import json
from statistics import mean, stdev

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.common import ROOT

EVAL = ROOT / "study" / "eval"
OUT = ROOT / "docs" / "figures"
OUT.mkdir(parents=True, exist_ok=True)
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
COLORS = {"Base (untuned)": "#9c9c9c", "SFT": "#257de0", "DPO": "#f47230", "GRPO": "#00b894"}
SETS = [("gsm8k", "GSM8K test\n(1,319 questions)"), ("svamp", "SVAMP\n(300 questions)"), ("asdiv", "ASDiv\n(2,174 questions)")]
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "axes.edgecolor": GRID, "text.color": INK,
                     "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2})


def rate(name, ds):
    return 100 * json.loads((EVAL / name / "summary.json").read_text())[ds]["accuracy"]


def seeds(method, ds):
    return [rate(f"b_{method}_s{s}", ds) for s in (1, 2, 3)]


# 1. main result: one panel per test set; every seed is a dot, the line is the mean of three seeds,
#    the dashed line is the untuned base model (dots, not bars, so the axis need not start at zero)
fig, axes = plt.subplots(1, 3, figsize=(10.5, 5.2), dpi=200, sharey=True)
names = list(COLORS)
for ax, (ds, title) in zip(axes, SETS):
    base = rate("b_base", ds)
    ax.axhline(base, color=COLORS[names[0]], lw=1.5, ls="--", zorder=1)
    for i, label in enumerate(names):
        vals = [base] if i == 0 else seeds(label.lower(), ds)
        m = mean(vals)
        xs = [i] if len(vals) == 1 else [i - 0.16, i, i + 0.16]
        ax.scatter(xs, vals, s=70, color=COLORS[label], edgecolor="white", linewidth=1.5, zorder=3)
        if len(vals) > 1:
            ax.hlines(m, i - 0.32, i + 0.32, color=INK, lw=1.6, zorder=4)
        ax.text(i, max(vals) + 1.3, f"{m:.1f}", ha="center", va="bottom", fontsize=11, color=INK,
                fontweight="bold" if label == "GRPO" else "normal")
    ax.set_title(title, fontsize=11, color=INK2, pad=8)
    ax.set_xticks(range(4), ["Base", "SFT", "DPO", "GRPO"])
    ax.set_xlim(-0.6, 3.6)
    ax.set_ylim(55, 93)
    ax.yaxis.grid(True, color=GRID, zorder=0)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.tick_params(length=0)
axes[0].set_ylabel("Exact-match solve rate (%)")
fig.suptitle("GRPO is the only method that improves on all three test sets", x=0.065, ha="left",
             fontsize=14, fontweight="bold")
fig.text(0.065, 0.875, "Qwen2.5-1.5B base, full fine-tuning, greedy decoding. Each dot is one seed; the black line and the number\n"
         "are the mean of 3 seeds; the dashed line is the untuned base model.", fontsize=9, color=INK2)
fig.subplots_adjust(top=0.78, bottom=0.08, left=0.065, right=0.99, wspace=0.06)
fig.savefig(OUT / "part_b_main.png")
plt.close(fig)

# 2. learning-rate checks on validation: DPO and GRPO both need 1e-5
fig, ax = plt.subplots(figsize=(8, 4.8), dpi=200)
base = rate("b_base", "gsm8k_val")
dpo = [(lr, rate(f"b_sweep/dpo_lr{tag}", "gsm8k_val")) for lr, tag in
       [(5e-7, "5e-07"), (1e-6, "1e-06"), (3e-6, "3e-06"), (1e-5, "1e-05"), (2e-5, "2e-05")]]
grpo = [(1e-6, rate("b_grpo_pilot_lr1e-6", "gsm8k_val")), (3e-6, rate("b_grpo_pilot_lr3e-6", "gsm8k_val")),
        (1e-5, rate("b_grpo_s1", "gsm8k_val"))]
ax.axhline(base, color=COLORS["Base (untuned)"], lw=2, ls="--", zorder=2)
ax.text(2.45e-5, base + 0.35, f"Base (untuned) {base:.1f}", color=INK2, fontsize=10, va="bottom")
for name, pts in (("DPO", dpo), ("GRPO", grpo)):
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color=COLORS[name], lw=2, marker="o", ms=8, mec="white", mew=2, zorder=3)
    for x, y in pts:
        below = name == "DPO" and x == 1e-6  # the two series nearly coincide at 1e-6
        ax.text(x, y - 0.7 if below else y + 0.7, f"{y:.1f}", ha="center", va="top" if below else "bottom",
                fontsize=10, color=INK)
    ax.text(xs[-1] * 1.12, ys[-1] - (0.9 if name == "DPO" else 0), name, color=INK, fontsize=11, fontweight="bold",
            va="top" if name == "DPO" else "center")
ax.set_xscale("log")
ax.set_xticks([5e-7, 1e-6, 3e-6, 1e-5, 2e-5], ["5e-7", "1e-6", "3e-6", "1e-5", "2e-5"])
ax.minorticks_off()
ax.set_xlim(4e-7, 7e-5)
ax.set_ylim(72, 92)
ax.set_xlabel("Learning rate")
ax.set_ylabel("Exact-match solve rate, GSM8K validation (%)")
ax.yaxis.grid(True, color=GRID, zorder=0)
for side in ("top", "right", "left"):
    ax.spines[side].set_visible(False)
ax.tick_params(length=0)
fig.suptitle("At 1e-6 or below, neither DPO nor GRPO moves away from the base model", x=0.09, ha="left",
             fontsize=13, fontweight="bold")
fig.text(0.09, 0.9, "Seed 1, 748 validation questions, greedy decoding. Learning rates were chosen on this split only.",
         fontsize=9, color=INK2)
fig.subplots_adjust(top=0.86, bottom=0.12, left=0.09, right=0.98)
fig.savefig(OUT / "part_b_lr.png")
plt.close(fig)
print("wrote", *(p.name for p in sorted(OUT.glob("part_b_*.png"))))

# 3. follow-up: first-run and follow-up variants of SFT and DPO side by side (filled = first run, ring = follow-up)
COLS = [("Base", "base", None, True), ("SFT\nreference\nsolutions", "b_sft", "SFT", True),
        ("SFT\nown correct\nanswers", "b2_sft", "SFT", False), ("DPO\n2 pairs per\nquestion", "b_dpo", "DPO", True),
        ("DPO\nall pairs +\nlikelihood", "b2_dpo", "DPO", False), ("GRPO", "b_grpo", "GRPO", True)]
fig, axes = plt.subplots(1, 3, figsize=(13, 5.6), dpi=200, sharey=True)
for ax, (ds, title) in zip(axes, SETS):
    base = rate("b_base", ds)
    ax.axhline(base, color=COLORS[names[0]], lw=1.5, ls="--", zorder=1)
    for i, (label, prefix, method, filled) in enumerate(COLS):
        vals = [base] if method is None else [rate(f"{prefix}_s{s}", ds) for s in (1, 2, 3)]
        color = COLORS[names[0]] if method is None else COLORS[method]
        m = mean(vals)
        xs = [i] if len(vals) == 1 else [i - 0.18, i, i + 0.18]
        ax.scatter(xs, vals, s=60, facecolor=color if filled else "white", edgecolor=color if not filled else "white",
                   linewidth=2 if not filled else 1.5, zorder=3)
        if len(vals) > 1:
            ax.hlines(m, i - 0.34, i + 0.34, color=INK, lw=1.6, zorder=4)
        ax.text(i, max(vals) + 1.3, f"{m:.1f}", ha="center", va="bottom", fontsize=10, color=INK,
                fontweight="bold" if not filled or label == "GRPO" else "normal")
    ax.set_title(title, fontsize=11, color=INK2, pad=8)
    ax.set_xticks(range(len(COLS)), [c[0] for c in COLS], fontsize=7.5)
    ax.set_xlim(-0.6, len(COLS) - 0.4)
    ax.set_ylim(55, 93)
    ax.yaxis.grid(True, color=GRID, zorder=0)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.tick_params(length=0)
axes[0].set_ylabel("Exact-match solve rate (%)")
fig.suptitle("SFT helps once it learns from the model's own checked answers; DPO is unchanged; GRPO stays ahead",
             x=0.05, ha="left", fontsize=13, fontweight="bold")
fig.text(0.05, 0.885, "Qwen2.5-1.5B base, greedy decoding. Each dot is one seed, the black line and number are the mean of 3 seeds, "
         "the dashed line is the untuned base model.\nFilled dots: first run. Rings: follow-up trained on the base model's "
         "own sampled answers (8 per training question).", fontsize=9, color=INK2)
fig.subplots_adjust(top=0.78, bottom=0.13, left=0.05, right=0.995, wspace=0.05)
fig.savefig(OUT / "part_b_followup.png")
plt.close(fig)
print("wrote part_b_followup.png")