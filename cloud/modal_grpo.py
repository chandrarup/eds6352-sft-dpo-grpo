"""Part B GRPO on a Modal H100 (training only; every checkpoint is scored on the local GPU afterwards).

modal run cloud/modal_grpo.py::smoke                                   # pass/fail checks, ~30 min
modal run --detach cloud/modal_grpo.py::train --name b_grpo_s1 --seed 1
modal run --detach cloud/modal_grpo.py::train --name b_grpo_random --seed 1 --extra "--reward random"
modal volume get grpo-out out/b_grpo_s1/final study/ckpt/b_grpo_s1/     # download the trained model

Outputs live on the Modal volume 'grpo-out' (/vol/out/<name>), so an interrupted run resumes from its last
checkpoint when the same command is run again. Functions shut down when they finish: nothing bills while idle.
"""
import os
import shutil
import subprocess
from pathlib import Path

import modal

LOCAL = Path(__file__).resolve().parents[1]
PROJ = "/root/proj"

image = (
    modal.Image.debian_slim(python_version="3.12")
    .apt_install("build-essential", "git", "procps")
    # same TRL release as the local machine; its vllm extra pins a compatible vLLM (>=0.20, <=0.30)
    .uv_pip_install("trl[vllm]==1.14.2", "datasets>=4.7", "accelerate>=1.4", "tensorboard", "huggingface_hub")
    .add_local_dir(LOCAL / "src", f"{PROJ}/src", copy=True, ignore=["__pycache__", "*.pyc"])
    .add_local_dir(LOCAL / "cloud", f"{PROJ}/cloud", copy=True, ignore=["__pycache__", "*.pyc"])
    .add_local_dir(LOCAL / "data" / "gsm8k", f"{PROJ}/data/gsm8k", copy=True)
    .add_local_file(LOCAL / "models" / "Qwen2.5-1.5B" / "generation_config.json",
                    f"{PROJ}/generation_config.local.json", copy=True)
)
app = modal.App("grpo-part-b", image=image)
vol = modal.Volume.from_name("grpo-out", create_if_missing=True)
ENV = {"PROJ": PROJ, "OUT_ROOT": "/vol/out", "HF_HOME": "/vol/hf_cache", "MICRO": "16", "PYTHONUNBUFFERED": "1"}


def prepare():
    """Base model weights on the volume (downloaded once), with the local generation_config.json so every
    checkpoint carries the same end-of-text settings as the models trained on the local machine."""
    from huggingface_hub import snapshot_download

    model = Path("/vol/models/Qwen2.5-1.5B")
    if not (model / "config.json").exists():
        snapshot_download("Qwen/Qwen2.5-1.5B", local_dir=str(model))
        vol.commit()
    shutil.copy(f"{PROJ}/generation_config.local.json", model / "generation_config.json")
    link = Path(PROJ) / "models" / "Qwen2.5-1.5B"
    link.parent.mkdir(parents=True, exist_ok=True)
    if not link.exists():
        link.symlink_to(model)
    os.makedirs("/vol/out", exist_ok=True)
    import torch, transformers, trl, vllm  # noqa: E401
    print("VERSIONS torch", torch.__version__, "| transformers", transformers.__version__, "| trl", trl.__version__,
          "| vllm", vllm.__version__, "| GPU", torch.cuda.get_device_name(0), flush=True)


def bash(script, *args):
    rc = subprocess.call(["bash", f"{PROJ}/cloud/{script}", *args], env={**os.environ, **ENV})
    vol.commit()
    return rc


@app.function(gpu="H100", volumes={"/vol": vol}, timeout=75 * 60)
def smoke_remote():
    prepare()
    shutil.rmtree("/vol/out/smoke", ignore_errors=True)
    rc = bash("smoke_test.sh")
    for f in ("run.log", "stress.log", "eval.log"):
        p = Path("/vol/out/smoke") / f
        if p.exists():
            print(f"---- tail of {f}\n" + p.read_text(errors="ignore")[-1500:], flush=True)
    return rc


@app.function(gpu="H100", volumes={"/vol": vol}, timeout=6 * 60 * 60)
def train_remote(name: str, seed: int, extra: str):
    prepare()
    return bash("run_grpo.sh", name, "--seed", str(seed), *extra.split())


@app.local_entrypoint()
def smoke():
    print("smoke exit", smoke_remote.remote())


@app.local_entrypoint()
def train(name: str, seed: int = 1, extra: str = ""):
    print("train exit", train_remote.remote(name, seed, extra))
