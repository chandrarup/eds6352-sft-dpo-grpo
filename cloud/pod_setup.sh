#!/usr/bin/env bash
# One-time setup on a Runpod GPU pod. Expects the project bundle unpacked at /workspace/proj
# (src/, data/gsm8k/, cloud/, models/Qwen2.5-1.5B/generation_config.json).
set -euo pipefail
cd /workspace/proj

export HF_HOME=/workspace/hf_cache
export PIP_ROOT_USER_ACTION=ignore

# the image's Python is externally managed, so everything goes into a virtual environment on the container disk
python -m venv /opt/venv
source /opt/venv/bin/activate
python -m pip install -q uv
# same TRL release as the local machine; its vllm extra pins a compatible vLLM (>=0.20, <=0.30)
uv pip install -q "trl[vllm]==1.14.2" "datasets>=4.7" "accelerate>=1.4" tensorboard

python - <<'PY'
import torch, transformers, trl, vllm, datasets
print("VERSIONS torch", torch.__version__, "| transformers", transformers.__version__, "| trl", trl.__version__,
      "| vllm", vllm.__version__, "| datasets", datasets.__version__)
assert torch.cuda.is_available(), "no GPU visible"
print("GPU", torch.cuda.get_device_name(0), round(torch.cuda.get_device_properties(0).total_memory / 2**30), "GB")
PY

# base model weights from the Hub; keep the local generation_config.json so every checkpoint carries the
# same end-of-text settings as the models trained on the local machine
cp models/Qwen2.5-1.5B/generation_config.json /tmp/generation_config.json
hf download Qwen/Qwen2.5-1.5B --local-dir models/Qwen2.5-1.5B --quiet
cp /tmp/generation_config.json models/Qwen2.5-1.5B/generation_config.json

python - <<'PY'
from src.common import load_gsm8k
print("DATA train", len(load_gsm8k("train")), "val", len(load_gsm8k("validation")))
PY
echo SETUP_OK
