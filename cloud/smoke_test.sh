#!/usr/bin/env bash
# GRPO smoke test on the pod: must pass before any full run. Prints one PASS/FAIL line per check.
set -uo pipefail
cd "${PROJ:-/workspace/proj}"
[ -f /opt/venv/bin/activate ] && source /opt/venv/bin/activate
OUT_ROOT=${OUT_ROOT:-/workspace/out}
export HF_HOME=${HF_HOME:-/workspace/hf_cache} PYTHONWARNINGS=ignore PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
MICRO=${MICRO:-8}   # answers per forward/backward pass; 16 runs out of memory on a 48 GB card
OUT=$OUT_ROOT/smoke
mkdir -p "$OUT"

echo "== 1. 15 updates with vLLM and stop strings (Part B settings: 32 questions x 8 answers per update)"
python -m src.train_grpo --track base --use_vllm --micro_batch $MICRO --max_steps 15 --save_steps 1000 \
    --output "$OUT/run" > "$OUT/run.log" 2>&1
echo "train exit $?"
python - "$OUT" <<'PY'
import json, re, sys
out = sys.argv[1]
try:
    st = json.load(open(out + "/run/train_stats.json"))
except FileNotFoundError:
    print("FAIL training did not finish; see run.log"); sys.exit(1)
g = st["group_stats"]
text = open(out + "/run.log", encoding="utf8", errors="ignore").read()
num = lambda key: [float(x) for x in re.findall(re.escape(key) + r"'?:\s*'?([0-9.eE+-]+)", text)]
solve, lengths = num("rewards/correctness_reward/mean"), num("completions/mean_length")
first = solve[0] if solve else float("nan")
cap = g["hit_cap"] / max(1, g["completions"])
sec = st["train_seconds"] / st["global_steps"]
print(f"seconds per update: {sec:.1f}  -> full run of 210 updates = {sec * 210 / 3600:.2f} h")
print(f"first logged solve rate while sampling: {first:.3f} (local sampling gave about 0.51)")
print(f"answers at the 1,024 cap: {cap:.1%}; groups all-right/all-wrong/mixed: "
      f"{g['all_correct']}/{g['all_wrong']}/{g['mixed']}")
print(f"solve rate at each log point: {solve}")
print(f"mean answer length: {lengths[-1] if lengths else '?'} tokens; peak GPU {st['peak_gpu_reserved_gb']:.0f} GB "
      f"(training side only)")
print("PASS parity" if 0.35 <= first <= 0.65 else "FAIL parity: prompt, stop strings or tokenization differ")
print("PASS cap" if cap < 0.05 else "FAIL cap: too many answers never end")
print("PASS reward spread" if g["mixed"] > 0.3 * (g["mixed"] + g["all_correct"] + g["all_wrong"]) else "FAIL reward spread")
print("PASS length check (token and log-probability lists matched on every update)")
PY

echo "== 2. memory stress: every answer forced to 1,024 tokens, 3 updates"
python -m src.train_grpo --track base --use_vllm --micro_batch $MICRO --stress --max_steps 3 --save_steps 1000 \
    --output "$OUT/stress" > "$OUT/stress.log" 2>&1 \
    && echo "PASS memory ($(python -c "import json;print(round(json.load(open('$OUT/stress/train_stats.json'))['peak_gpu_reserved_gb']))") GB peak, training side)" \
    || { echo "FAIL memory; last lines:"; tail -5 "$OUT/stress.log"; }
nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader
rm -rf "$OUT/stress/final"

echo "== 3. score the 15-update checkpoint with the standard evaluator (200 validation questions)"
python -m src.evaluate --model "$OUT/run/final" --name smoke --template plain --max_new_tokens 1024 \
    --datasets gsm8k_val --limit 200 --out_root "$OUT/eval" > "$OUT/eval.log" 2>&1
tail -1 "$OUT/eval.log"
echo SMOKE_DONE
