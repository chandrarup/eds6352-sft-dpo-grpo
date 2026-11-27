#!/usr/bin/env bash
# Full Part B GRPO run on the pod (resumes from the last checkpoint if interrupted).
#   bash cloud/run_grpo.sh b_grpo_s1 --seed 1
#   bash cloud/run_grpo.sh b_grpo_random --seed 1 --reward random
set -uo pipefail
NAME=$1; shift
cd "${PROJ:-/workspace/proj}"
[ -f /opt/venv/bin/activate ] && source /opt/venv/bin/activate
OUT_ROOT=${OUT_ROOT:-/workspace/out}
export HF_HOME=${HF_HOME:-/workspace/hf_cache} PYTHONWARNINGS=ignore PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
MICRO=${MICRO:-8}   # answers per forward/backward pass; 16 runs out of memory on a 48 GB card
OUT=$OUT_ROOT/$NAME
mkdir -p "$OUT"
python -m src.train_grpo --track base --use_vllm --micro_batch $MICRO --save_steps 25 --save_total_limit 1 \
    --output "$OUT" "$@" >> "$OUT/train.log" 2>&1
RC=$?
echo "train exit $RC" | tee -a "$OUT/train.log"
if [ $RC -eq 0 ]; then
    # validation score on the pod, so the seed-1 check does not wait for the download
    python -m src.evaluate --model "$OUT/final" --name "$NAME" --template plain --max_new_tokens 1024 \
        --datasets gsm8k_val --out_root $OUT_ROOT/eval >> "$OUT/eval.log" 2>&1
    tail -1 "$OUT/eval.log"
    rm -rf "$OUT"/checkpoint-*   # keep only the final model (3 GB) for download
    echo "RUN_DONE $NAME"
fi
