"""DPO after SFT (base-model track, resumable): the standard DPO setup of Rafailov et al. 2023.

python -m src.run_study_b4

Start model = reference model = b2_sft_s1 (SFT on the base model's own correct answers, the SFT variant that
beats the base model). The pairs are sampled from that SFT model itself (8 answers per training question).
  b4_sftdpo      plain DPO                      (learning rate 1e-5, 2 epochs, seed 1)
  b4_sftdpo_nll  DPO + log-likelihood term on the chosen answer (Pang et al. 2024)
Both arms are scored on GSM8K validation and on the three test sets; selection between them uses validation only.
"""
import json
import os
import subprocess
import sys
import time

from src.common import ROOT

STUDY = ROOT / "study"
CKPT, EVAL, LOGS = STUDY / "ckpt", STUDY / "eval", STUDY / "logs"
ENV = {**os.environ, "HF_HOME": str(ROOT / ".hf_cache"), "HF_HUB_DISABLE_SYMLINKS_WARNING": "1",
       "PYTHONWARNINGS": "ignore", "HF_HUB_OFFLINE": "1"}
START = CKPT / "b2_sft_s1" / "final"
PAIRS = ROOT / "data" / "study_dpo_sft"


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


stage("b4_dpo_data", PAIRS / "dpo_stats.json",
      ["-m", "src.build_dpo_data", "--track", "base", "--model", str(START), "--out_dir", str(PAIRS)])
print(json.loads((PAIRS / "dpo_stats.json").read_text()), flush=True)

for name, extra in (("b4_sftdpo", []), ("b4_sftdpo_nll", ["--sft_weight", "1.0"])):
    out = CKPT / name
    stage(f"train_{name}", out / "final" / "config.json",
          ["-m", "src.train_dpo", "--track", "base", "--model", str(START), "--pairs", str(PAIRS / "dpo_pairs.jsonl"),
           "--lr", "1e-5", "--seed", "1", "--output", str(out), *extra])
    stage(f"eval_{name}", EVAL / name / "asdiv_predictions.jsonl",
          ["-m", "src.evaluate", "--model", str(out / "final"), "--name", name,
           "--datasets", "gsm8k_val,gsm8k,svamp,asdiv", "--template", "plain", "--max_new_tokens", "1024",
           "--repetition_penalty", "1.0"])
print("DPO-after-SFT experiment complete", flush=True)
