"""Full study pipeline (resumable): baseline, SFT sweep on validation, 3 seeds x {SFT, DPO, GRPO}, evaluation.

python -m src.run_study
Each stage is skipped when its output already exists; logs go to study/logs/<stage>.log.
"""
import itertools
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

from src.common import BASE_MODEL, ROOT

STUDY = ROOT / "study"
CKPT, EVAL, LOGS = STUDY / "ckpt", STUDY / "eval", STUDY / "logs"
for d in (CKPT, EVAL, LOGS):
    d.mkdir(parents=True, exist_ok=True)

SEEDS = [1, 2, 3]
AUDIT_SEED = 1  # seed whose models feed the human audit and judge calibration (fixed in advance)
SFT_LRS = [2e-6, 5e-6, 1e-5]
SFT_EPOCHS = [1, 2, 3]
TEST_SETS = "gsm8k,svamp,asdiv"

ENV = {**os.environ, "HF_HOME": str(ROOT / ".hf_cache"), "HF_HUB_DISABLE_SYMLINKS_WARNING": "1",
       "PYTHONWARNINGS": "ignore", "HF_HUB_OFFLINE": "1"}


def stage(name, done: Path, args):
    name = name.replace("/", "_")
    if done.exists():
        print(f"[skip] {name}", flush=True)
        return
    print(f"[{time.strftime('%H:%M:%S')}] start {name}", flush=True)
    with open(LOGS / f"{name}.log", "w", encoding="utf-8") as log:
        rc = subprocess.call([sys.executable, *args], cwd=ROOT, env=ENV, stdout=log, stderr=subprocess.STDOUT)
    if rc != 0:
        raise SystemExit(f"{name} failed (exit {rc}); see {LOGS / f'{name}.log'}")
    print(f"[{time.strftime('%H:%M:%S')}] done  {name}", flush=True)


def evaluate(name, model, datasets=TEST_SETS):
    summary = EVAL / name / "summary.json"
    have = json.loads(summary.read_text()) if summary.exists() else {}
    todo = [d for d in datasets.split(",") if d not in have]
    if todo:
        stage(f"eval_{name}_{'_'.join(todo)}", EVAL / name / "__never__",
              ["-m", "src.evaluate", "--model", str(model), "--name", name, "--datasets", ",".join(todo)])


# 1. baseline -------------------------------------------------------------------------------------
evaluate("baseline", BASE_MODEL, TEST_SETS + ",gsm8k_val")

# 2. SFT sweep on the validation split (seed 1) --------------------------------------------------
sweep = []
for lr, ep in itertools.product(SFT_LRS, SFT_EPOCHS):
    tag = f"sft_lr{lr:g}_ep{ep}"
    out = CKPT / "sft_sweep" / tag
    stage(f"train_{tag}", out / "final" / "config.json",
          ["-m", "src.train_sft", "--lr", str(lr), "--epochs", str(ep), "--seed", "1", "--output", str(out)])
    evaluate(f"sweep/{tag}", out / "final", "gsm8k_val")
    acc = json.loads((EVAL / "sweep" / tag / "summary.json").read_text())["gsm8k_val"]["accuracy"]
    sweep.append({"tag": tag, "lr": lr, "epochs": ep, "val_accuracy": acc})
best = max(sweep, key=lambda r: r["val_accuracy"])
(STUDY / "sft_sweep.json").write_text(json.dumps({"runs": sweep, "best": best}, indent=2))
print("SFT sweep best:", best, flush=True)

# seed 1 of SFT = the selected sweep run
if not (CKPT / "sft_s1" / "final" / "config.json").exists():
    shutil.copytree(CKPT / "sft_sweep" / best["tag"], CKPT / "sft_s1", dirs_exist_ok=True)

# 3. DPO preference data (sampled once from the base model) ----------------------------------------
stage("dpo_data", ROOT / "data" / "study_dpo" / "dpo_stats.json", ["-m", "src.build_dpo_data"])

# 4. three seeds per method, each evaluated right after training -----------------------------------
for seed in SEEDS:
    for method in ("sft", "dpo", "grpo"):
        out = CKPT / f"{method}_s{seed}"
        if method == "sft":
            args = ["-m", "src.train_sft", "--lr", str(best["lr"]), "--epochs", str(best["epochs"])]
        else:
            args = ["-m", f"src.train_{method}"]
        stage(f"train_{method}_s{seed}", out / "final" / "config.json",
              [*args, "--seed", str(seed), "--output", str(out)])
        evaluate(f"{method}_s{seed}", out / "final",
                 TEST_SETS + (",gsm8k_val" if seed == AUDIT_SEED else ""))

print("study complete", flush=True)
