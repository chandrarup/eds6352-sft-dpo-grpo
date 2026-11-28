"""Part B follow-up: SFT and DPO trained on the base model's own sampled answers (same 8 answers per training
question that GRPO sees in one epoch). Nothing from the first Part B run is changed or overwritten.

python -m src.run_study_b2      (resumable: finished stages are skipped)

  b2_sft_rft   SFT on every distinct correct sampled answer (rejection-sampling fine-tuning, Yuan et al. 2023)
  b2_dpo_nll   DPO + log-likelihood term on the chosen answer (Pang et al. 2024), original 10,014 pairs
  b2_dpo_all   DPO on pairs that use every sampled answer (32,218 pairs)
  b2_dpo_all_nll  both changes

Each variant is first run with seed 1 and scored on the GSM8K validation split. The best SFT variant and the
best DPO variant are then trained with seeds 2 and 3 and scored on the three test sets, but only if the pilot
beats the first-run seed-1 model of that method on validation.
"""
import json
import os
import shutil
import subprocess
import sys
import time

from src.common import DATA, ROOT

STUDY = ROOT / "study"
CKPT, EVAL, LOGS = STUDY / "ckpt", STUDY / "eval", STUDY / "logs"
MAX_NEW_TOKENS, REP_PENALTY = 1024, 1.0
TEST_SETS = "gsm8k,svamp,asdiv"
SELF = DATA / "study_selfgen"
ENV = {**os.environ, "HF_HUB_OFFLINE": "1", "PYTHONWARNINGS": "ignore", "PYTHONUNBUFFERED": "1"}


def stage(name, done, args):
    if done.exists():
        print(f"[skip] {name}", flush=True)
        return
    print(f"[{time.strftime('%H:%M:%S')}] start {name}", flush=True)
    with open(LOGS / f"{name}.log", "w", encoding="utf-8") as log:
        rc = subprocess.call([sys.executable, *args], cwd=ROOT, env=ENV, stdout=log, stderr=subprocess.STDOUT)
    if rc != 0:
        raise SystemExit(f"{name} failed (exit {rc}); see {LOGS / f'{name}.log'}")
    print(f"[{time.strftime('%H:%M:%S')}] done  {name}", flush=True)


def evaluate(name, model, datasets):
    summary = EVAL / name / "summary.json"
    have = json.loads(summary.read_text()) if summary.exists() else {}
    todo = [d for d in datasets.split(",") if d not in have]
    if todo:
        stage(f"eval_{name.replace('/', '_')}_{'_'.join(todo)}", EVAL / name / "__never__",
              ["-m", "src.evaluate", "--model", str(model), "--name", name, "--datasets", ",".join(todo),
               "--template", "plain", "--max_new_tokens", str(MAX_NEW_TOKENS), "--repetition_penalty", str(REP_PENALTY)])
    return json.loads(summary.read_text())


def val(name):
    return json.loads((EVAL / name / "summary.json").read_text())["gsm8k_val"]["accuracy"]


stage("b2_selfgen_data", SELF / "stats.json", ["-m", "src.build_selfgen_data"])

SFT = {  # tag -> training arguments (seed and output are added)
    "sft_rft_lr1e-05": ["-m", "src.train_sft", "--track", "base", "--data", str(SELF / "sft_correct.jsonl"),
                        "--lr", "1e-5", "--epochs", "1"],
    "sft_rft_lr5e-06": ["-m", "src.train_sft", "--track", "base", "--data", str(SELF / "sft_correct.jsonl"),
                        "--lr", "5e-6", "--epochs", "1"],
    # added after the first two left the model at the base score (76.6, 76.7): a stronger push
    "sft_rft_lr2e-05": ["-m", "src.train_sft", "--track", "base", "--data", str(SELF / "sft_correct.jsonl"),
                        "--lr", "2e-5", "--epochs", "1"],
    "sft_rft_lr1e-05_ep3": ["-m", "src.train_sft", "--track", "base", "--data", str(SELF / "sft_correct.jsonl"),
                            "--lr", "1e-5", "--epochs", "3"],
    # 3 epochs helped (79.6 against 76.6 for 1 epoch), so one step further in strength
    "sft_rft_lr2e-05_ep3": ["-m", "src.train_sft", "--track", "base", "--data", str(SELF / "sft_correct.jsonl"),
                            "--lr", "2e-5", "--epochs", "3"],
}
DPO = {
    # the first-run DPO (b_dpo_s*) was 2 epochs over 10,014 pairs = 314 updates; dpo_nll keeps that so that the
    # log-likelihood term is the only change. The all-pairs variants run 1 epoch over 32,218 pairs = 504 updates.
    "dpo_nll": ["-m", "src.train_dpo", "--track", "base", "--lr", "1e-5", "--epochs", "2", "--sft_weight", "1.0"],
    "dpo_all": ["-m", "src.train_dpo", "--track", "base", "--lr", "1e-5", "--epochs", "1",
                "--pairs", str(SELF / "dpo_pairs_all.jsonl")],
    "dpo_all_nll": ["-m", "src.train_dpo", "--track", "base", "--lr", "1e-5", "--epochs", "1",
                    "--pairs", str(SELF / "dpo_pairs_all.jsonl"), "--sft_weight", "1.0"],
}
results = {"reference": {"b_base": val("b_base"), "b_sft_s1": val("b_sft_s1"), "b_dpo_s1": val("b_dpo_s1"),
                         "b_grpo_s1": val("b_grpo_s1")}, "pilots": {}}
best = {}
for family, variants in (("sft", SFT), ("dpo", DPO)):
    for tag, args in variants.items():
        out = CKPT / "b2_pilot" / tag
        stage(f"train_b2_{tag}", out / "final" / "config.json", [*args, "--seed", "1", "--output", str(out)])
        evaluate(f"b2_pilot/{tag}", out / "final", "gsm8k_val")
        results["pilots"][tag] = val(f"b2_pilot/{tag}")
        print(f"pilot {tag}: validation {results['pilots'][tag]:.4f}", flush=True)
        (STUDY / "b2_pilots.json").write_text(json.dumps(results, indent=2))
    best[family] = max(variants, key=lambda t: results["pilots"][t])
    print(f"best {family} variant: {best[family]} ({results['pilots'][best[family]]:.4f})", flush=True)
results["best"] = best
(STUDY / "b2_pilots.json").write_text(json.dumps(results, indent=2))

FIRST_RUN = {"sft": "b_sft_s1", "dpo": "b_dpo_s1"}
for family, variants in (("sft", SFT), ("dpo", DPO)):
    tag = best[family]
    if results["pilots"][tag] <= results["reference"][FIRST_RUN[family]]:  # gate: no gain on validation
        print(f"{family}: best pilot {tag} does not beat {FIRST_RUN[family]} on validation; no seeds trained", flush=True)
        continue
    for seed in (1, 2, 3):
        name = f"b2_{family}_s{seed}"
        out = CKPT / name
        if seed == 1 and not (out / "final" / "config.json").exists():
            shutil.copytree(CKPT / "b2_pilot" / tag, out, dirs_exist_ok=True)
        stage(f"train_{name}", out / "final" / "config.json",
              [*variants[tag], "--seed", str(seed), "--output", str(out)])
        evaluate(name, out / "final", TEST_SETS + (",gsm8k_val" if seed == 1 else ""))
print("part B follow-up complete", flush=True)
