"""Figures for the final report. All numbers are exact-match solve rates (%) with the corrected answer reader
(docs/experiment_log.md entries 37 to 50), or Claude Haiku 5.5 judge / human grades (entries 39, 42, 48)."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

OUT = Path(__file__).with_name("figures")
OUT.mkdir(exist_ok=True)
plt.rcParams.update({"font.family": "Calibri", "font.size": 9, "axes.spines.top": False,
                     "axes.spines.right": False, "savefig.dpi": 300})
C = {"base": "#8D99AE", "sft": "#3B6FD8", "dpo": "#E37B2C", "grpo": "#7A4FD0", "navy": "#14213D",
     "light": "#EEF1F6"}


def box(ax, x, y, w, h, text, fc, ec=None, color="white", size=8.5, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.01,rounding_size=0.015",
                                fc=fc, ec=ec or fc, lw=1))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", color=color, fontsize=size,
            fontweight="bold" if bold else "normal", linespacing=1.25)


def arrow(ax, x1, y1, x2, y2, color="#566078"):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle="-|>", color=color, lw=1.2, shrinkA=0, shrinkB=0))


# Figure 1: the model (decoder-only transformer) with its main hyperparameters
fig, ax = plt.subplots(figsize=(6.6, 2.55))
ax.set_xlim(-0.015, 1.015); ax.set_ylim(0, 1); ax.axis("off")
box(ax, 0.00, 0.40, 0.13, 0.22, "Question text\n(plain prompt)", C["light"], "#9AA6C4", C["navy"])
arrow(ax, 0.13, 0.51, 0.165, 0.51)
box(ax, 0.165, 0.40, 0.11, 0.22, "Embedding\n1,536 values\nper position", C["light"], "#9AA6C4", C["navy"], 8)
arrow(ax, 0.275, 0.51, 0.31, 0.51)
ax.add_patch(FancyBboxPatch((0.31, 0.05), 0.37, 0.90, boxstyle="round,pad=0.01,rounding_size=0.02",
                            fc="white", ec=C["navy"], lw=1.4, ls="--"))
ax.text(0.495, 0.90, "Decoder block, repeated 28 times", ha="center", fontsize=9, fontweight="bold", color=C["navy"])
box(ax, 0.33, 0.62, 0.33, 0.17, "RMSNorm → self-attention (RoPE)\n12 query heads, 2 key/value heads",
    C["navy"], size=7.5)
box(ax, 0.33, 0.38, 0.33, 0.17, "RMSNorm → SwiGLU feed-forward\n1,536 → 8,960 → 1,536", C["navy"], size=7.5)
box(ax, 0.33, 0.12, 0.33, 0.17, "Residual path around each part\ncausal mask: sees only earlier text",
    "#5D6B8E", size=7.5)
arrow(ax, 0.68, 0.51, 0.715, 0.51)
box(ax, 0.715, 0.40, 0.12, 0.22, "Output layer\n(tied to the\nembedding)", C["light"], "#9AA6C4", C["navy"], 8)
arrow(ax, 0.835, 0.51, 0.865, 0.51)
box(ax, 0.865, 0.40, 0.135, 0.22, "Next word piece,\nrepeated until a\nstop or 1,024", C["light"], "#9AA6C4", C["navy"], 8)
ax.text(0.0, 0.10, "Qwen2.5-1.5B (base)\n1,543,714,304 parameters\nall trained, bf16", fontsize=8.5,
        color=C["navy"], va="bottom")
ax.text(0.715, 0.10, "Context window: 32,768 positions\nAnswer cap: 1,024; no input is cut", fontsize=8,
        color=C["navy"], va="bottom")
fig.savefig(OUT / "fig1_model.png", bbox_inches="tight"); plt.close(fig)

# Figure 2: the three training methods side by side
fig, ax = plt.subplots(figsize=(6.6, 3.0))
ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
rows = [
    ("SFT", C["sft"], 0.70, ["Training question", "Reference solution\n(from GSM8K)", "Raise the probability\nof every word of it",
                             "Same data each epoch"]),
    ("DPO", C["dpo"], 0.385, ["Base model answers\neach question 8 times\n(once, before training)", "Pair a right answer\nwith a wrong one",
                              "Raise right vs wrong,\nrelative to a frozen\ncopy (β = 0.1)", "Same pairs each epoch"]),
    ("GRPO", C["grpo"], 0.07, ["Current model answers\neach question 8 times", "Score each answer:\n1 right, 0 wrong",
                               "Advantage =\n(score − mean) / spread", "New answers from the\nupdated model at\nevery update"]),
]
for name, col, y, steps in rows:
    box(ax, 0.0, y, 0.09, 0.23, name, col, size=10, bold=True)
    xs = [0.115, 0.335, 0.555, 0.775]
    for i, (x, s) in enumerate(zip(xs, steps)):
        box(ax, x, y, 0.20, 0.23, s, "white" if i < 3 else C["light"], col, C["navy"], 8)
        if i < 3:
            arrow(ax, x + 0.20, y + 0.115, x + 0.22, y + 0.115, col)
    arrow(ax, 0.09, y + 0.115, 0.115, y + 0.115, col)
ax.set_ylim(-0.12, 1)
ax.annotate("", xy=(0.215, 0.065), xytext=(0.875, 0.065), arrowprops=dict(arrowstyle="-|>", color=C["grpo"], lw=1.2,
            connectionstyle="arc3,rad=-0.12"))
ax.text(0.545, -0.09, "loop: 210 updates × 32 questions × 8 answers", ha="center", fontsize=7.5, color=C["grpo"])
fig.savefig(OUT / "fig2_methods.png", bbox_inches="tight"); plt.close(fig)

# Figure 3: main result, grouped bars per test set and pooled
sets = ["GSM8K test\n(1,319)", "SVAMP\n(300)", "ASDiv\n(2,174)", "All 3,793\n(pooled)"]
data = {"Base model": ([64.8, 76.3, 81.5, 75.3], C["base"]),
        "SFT (reference solutions)": ([61.0, 66.0, 79.6, 72.1], C["sft"]),
        "DPO": ([70.2, 72.1, 81.2, 76.7], C["dpo"]),
        "GRPO": ([77.8, 81.3, 88.2, 84.0], C["grpo"])}
fig, ax = plt.subplots(figsize=(6.6, 2.6))
w = 0.2
for i, (lab, (vals, col)) in enumerate(data.items()):
    xs = [j + (i - 1.5) * w for j in range(4)]
    bars = ax.bar(xs, vals, w * 0.92, color=col, label=lab)
    for x, v in zip(xs, vals):
        ax.text(x, v + 1, f"{v:.1f}", ha="center", fontsize=7)
ax.set_xticks(range(4)); ax.set_xticklabels(sets)
ax.set_ylim(0, 100); ax.set_ylabel("Exact-match solve rate (%)")
ax.legend(ncol=4, frameon=False, loc="upper center", bbox_to_anchor=(0.5, 1.16), fontsize=8)
ax.yaxis.grid(True, color="#E3E7EF"); ax.set_axisbelow(True)
fig.savefig(OUT / "fig3_main.png", bbox_inches="tight"); plt.close(fig)

# Figure 4: every version we trained, pooled over all 3,793 test questions
rows = [("Base model", 75.3, C["base"], ""),
        ("SFT on reference solutions", 72.1, C["sft"], "3 runs"),
        ("SFT on its own right answers", 77.2, C["sft"], "3 runs"),
        ("DPO, 2 pairs per question", 76.7, C["dpo"], "3 runs"),
        ("DPO, all pairs + likelihood term", 77.4, C["dpo"], "3 runs"),
        ("DPO, fresh pairs, second round", 75.7, "#F4C29B", "1 run"),
        ("DPO from SFT + likelihood term", 78.4, "#F4C29B", "1 run"),
        ("GRPO, random score (control)", 76.9, "#C9B8EE", "1 run"),
        ("GRPO after SFT", 82.4, "#C9B8EE", "1 run"),
        ("GRPO", 84.0, C["grpo"], "3 runs")]
fig, ax = plt.subplots(figsize=(6.6, 2.9))
for i, (lab, v, col, n) in enumerate(rows[::-1]):
    ax.barh(i, v, 0.7, color=col)
    ax.text(max(v, 75.3) + 0.8, i, f"{v:.1f}" + (f"  ({n})" if n else ""), va="center", fontsize=7.5)
ax.set_yticks(range(len(rows))); ax.set_yticklabels([r[0] for r in rows[::-1]], fontsize=8)
ax.set_xlim(0, 100); ax.set_xlabel("Exact-match solve rate, all 3,793 test questions (%)")
ax.axvline(75.3, color=C["base"], ls="--", lw=1)
fig.savefig(OUT / "fig4_versions.png", bbox_inches="tight"); plt.close(fig)

# Figure 5: judge against human consensus, row percentages
m = [[55, 0, 2], [28, 10, 2], [2, 10, 191]]
labels = ["Invalid (0)", "Partly (1)", "Fully valid (2)"]
fig, ax = plt.subplots(figsize=(3.6, 2.4))
pct = [[100 * c / sum(r) for c in r] for r in m]
ax.imshow(pct, cmap="Blues", vmin=0, vmax=100)
for i in range(3):
    for j in range(3):
        ax.text(j, i, f"{pct[i][j]:.1f}%\n({m[i][j]})", ha="center", va="center", fontsize=8,
                color="white" if pct[i][j] > 55 else C["navy"])
ax.set_xticks(range(3)); ax.set_xticklabels(labels, fontsize=8)
ax.set_yticks(range(3)); ax.set_yticklabels([f"{l}\nn = {sum(r)}" for l, r in zip(labels, m)], fontsize=8)
ax.set_xlabel("Judge grade (Claude Haiku 5.5)"); ax.set_ylabel("Human consensus grade")
for s in ax.spines.values():
    s.set_visible(False)
fig.savefig(OUT / "fig5_confusion.png", bbox_inches="tight"); plt.close(fig)
print("figures written to", OUT)



