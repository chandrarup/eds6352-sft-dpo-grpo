"""Re-sampling experiment for DPO (base-model track, resumable): does refreshing the pairs help?

python -m src.run_study_b3

Both arms start from the trained first-round DPO model (b_dpo_s1) and train one more round with the same
settings (learning rate 1e-5, 2 epochs, seed 1). They differ only in the pairs:
  b3_dpo_fresh : pairs re-sampled from b_dpo_s1 itself (8 answers per training question)
  b3_dpo_stale : the original pairs sampled from the base model (control for "more training")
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
START = CKPT / "b_dpo_s1" / "final"
FRESH = ROOT / "data" / "study_dpo_base_round2"
STALE_PAIRS = ROOT / "data" / "study_dpo_base" / "dpo_pairs.jsonl"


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


stage("b3_dpo_data", FRESH / "dpo_stats.json",
      ["-m", "src.build_dpo_data", "--track", "base", "--model", str(START), "--out_dir", str(FRESH)])
print(json.loads((FRESH / "dpo_stats.json").read_text()), flush=True)

for name, pairs in (("b3_dpo_fresh", FRESH / "dpo_pairs.jsonl"), ("b3_dpo_stale", STALE_PAIRS)):
    out = CKPT / name
    stage(f"train_{name}", out / "final" / "config.json",
          ["-m", "src.train_dpo", "--track", "base", "--model", str(START), "--pairs", str(pairs),
           "--lr", "1e-5", "--seed", "1", "--output", str(out)])
    stage(f"eval_{name}", EVAL / name / "asdiv_predictions.jsonl",
          ["-m", "src.evaluate", "--model", str(out / "final"), "--name", name,
           "--datasets", "gsm8k_val,gsm8k,svamp,asdiv", "--template", "plain", "--max_new_tokens", "1024",
           "--repetition_penalty", "1.0"])
print("re-sampling experiment complete", flush=True)
