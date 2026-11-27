"""Part B pipeline (base-model track, resumable): everything that runs on the local GPU.

python -m src.run_study_b

Starting model Qwen2.5-1.5B, plain prompt, 1,024-token cap. Every checkpoint and eval directory carries a
'b_' prefix so nothing from Part A (run_study.py) is skipped, reused or overwritten.

Stages: baseline -> SFT sweep on validation -> DPO pairs -> DPO learning-rate check on validation ->
3 seeds of SFT and DPO -> evaluation. GRPO runs in the cloud (src.train_grpo --track base --use_vllm);
once a checkpoint is downloaded to study/ckpt/<name>/final it is evaluated here like every other system.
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

from src.common import BASE_PT_MODEL, ROOT

STUDY = ROOT / "study"
CKPT, EVAL, LOGS = STUDY / "ckpt", STUDY / "eval", STUDY / "logs"
for d in (CKPT, EVAL, LOGS):
    d.mkdir(parents=True, exist_ok=True)

SEEDS = [1, 2, 3]
AUDIT_SEED = 1  # seed whose models feed the human audit and the judge (fixed in advance)
SFT_LRS = [5e-6, 1e-5, 2e-5]
SFT_EPOCHS = [1, 2, 3]
DPO_LRS = [5e-7, 1e-6, 3e-6, 1e-5, 2e-5]  # 1e-5 and 2e-5 added Nov 27: the first three barely moved the model
TEST_SETS = "gsm8k,svamp,asdiv"
MAX_NEW_TOKENS = 1024
REP_PENALTY = 1.0  # off for every system; chosen on validation (see generation.py)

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


def evaluate(name, model, datasets=TEST_SETS, template="plain"):
    """Evaluate with the Part B decoding setup and refuse to mix results from any other setup."""
    summary = EVAL / name / "summary.json"

    def check():
        have = json.loads(summary.read_text()) if summary.exists() else {}
        got = (have.get("template"), have.get("max_new_tokens"), have.get("repetition_penalty"))
        if have and got != (template, MAX_NEW_TOKENS, REP_PENALTY):
            raise SystemExit(f"{summary} was produced with (template, cap, penalty) = {got}, "
                             f"expected {(template, MAX_NEW_TOKENS, REP_PENALTY)}; move it away and re-run")
        return have

    todo = [d for d in datasets.split(",") if d not in check()]
    if todo:
        stage(f"eval_{name}_{'_'.join(todo)}", EVAL / name / "__never__",
              ["-m", "src.evaluate", "--model", str(model), "--name", name, "--datasets", ",".join(todo),
               "--template", template, "--max_new_tokens", str(MAX_NEW_TOKENS), "--repetition_penalty", str(REP_PENALTY)])
    return check()


def val_score(name):
    return json.loads((EVAL / name / "summary.json").read_text())["gsm8k_val"]["accuracy"]


# 1. baseline -------------------------------------------------------------------------------------
evaluate("b_base", BASE_PT_MODEL, TEST_SETS + ",gsm8k_val")
print(f"base validation solve rate: {val_score('b_base'):.4f}", flush=True)

def eval_grpo(names):
    for name in names:
        if (CKPT / name / "final" / "config.json").exists():
            evaluate(name, CKPT / name / "final", TEST_SETS + ",gsm8k_val")
        else:
            print(f"[wait] {name}: no checkpoint at study/ckpt/{name}/final yet", flush=True)


# 1b. the three GRPO seeds and the 3e-6 pilot are scored early: they need nothing from the stages below
eval_grpo(["b_grpo_s1", "b_grpo_s2", "b_grpo_s3", "b_grpo_pilot_lr3e-6"])

# 2. SFT sweep on the validation split (seed 1) --------------------------------------------------
sweep = []
for lr, ep in itertools.product(SFT_LRS, SFT_EPOCHS):
    tag = f"sft_lr{lr:g}_ep{ep}"
    out = CKPT / "b_sft_sweep" / tag
    stage(f"train_b_{tag}", out / "final" / "config.json",
          ["-m", "src.train_sft", "--track", "base", "--lr", str(lr), "--epochs", str(ep), "--seed", "1",
           "--output", str(out)])
    evaluate(f"b_sweep/{tag}", out / "final", "gsm8k_val")
    sweep.append({"tag": tag, "lr": lr, "epochs": ep, "val_accuracy": val_score(f"b_sweep/{tag}")})
best_sft = max(sweep, key=lambda r: r["val_accuracy"])
(STUDY / "b_sft_sweep.json").write_text(json.dumps({"runs": sweep, "best": best_sft}, indent=2))
print("SFT sweep best:", best_sft, flush=True)
if not (CKPT / "b_sft_s1" / "final" / "config.json").exists():  # seed 1 = the selected sweep run
    shutil.copytree(CKPT / "b_sft_sweep" / best_sft["tag"], CKPT / "b_sft_s1", dirs_exist_ok=True)

# 3. DPO preference data (sampled once from the base model) ----------------------------------------
stage("b_dpo_data", ROOT / "data" / "study_dpo_base" / "dpo_stats.json",
      ["-m", "src.build_dpo_data", "--track", "base"])

# 4. DPO learning-rate check on the validation split (seed 1) --------------------------------------
check = []
for lr in DPO_LRS:
    tag = f"dpo_lr{lr:g}"
    out = CKPT / "b_dpo_sweep" / tag
    stage(f"train_b_{tag}", out / "final" / "config.json",
          ["-m", "src.train_dpo", "--track", "base", "--lr", str(lr), "--seed", "1", "--output", str(out)])
    evaluate(f"b_sweep/{tag}", out / "final", "gsm8k_val")
    check.append({"tag": tag, "lr": lr, "val_accuracy": val_score(f"b_sweep/{tag}")})
best_dpo = max(check, key=lambda r: r["val_accuracy"])
(STUDY / "b_dpo_sweep.json").write_text(json.dumps({"runs": check, "best": best_dpo}, indent=2))
print("DPO learning-rate check best:", best_dpo, flush=True)
if not (CKPT / "b_dpo_s1" / "final" / "config.json").exists():
    shutil.copytree(CKPT / "b_dpo_sweep" / best_dpo["tag"], CKPT / "b_dpo_s1", dirs_exist_ok=True)

# 5. three seeds of SFT and DPO, each evaluated right after training --------------------------------
for seed in SEEDS:
    for method in ("sft", "dpo"):
        out = CKPT / f"b_{method}_s{seed}"
        if method == "sft":
            args = ["-m", "src.train_sft", "--track", "base", "--lr", str(best_sft["lr"]),
                    "--epochs", str(best_sft["epochs"])]
        else:
            args = ["-m", "src.train_dpo", "--track", "base", "--lr", str(best_dpo["lr"])]
        stage(f"train_b_{method}_s{seed}", out / "final" / "config.json",
              [*args, "--seed", str(seed), "--output", str(out)])
        evaluate(f"b_{method}_s{seed}", out / "final", TEST_SETS + (",gsm8k_val" if seed == AUDIT_SEED else ""))

# 6. cloud-trained GRPO checkpoints, evaluated here once they are downloaded -----------------------
# b_grpo_s1..3 use learning rate 1e-5, picked on validation from the pilots {1e-6, 3e-6, 1e-5} (seed 1)
eval_grpo(["b_grpo_random", "b_grpo_pilot_lr1e-6"])  # slow (random-reward answers run long) or minor: last

print("part B local pipeline complete", flush=True)
