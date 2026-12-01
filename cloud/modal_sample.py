"""Sample K answers per GSM8K training question from a checkpoint on a Modal H100 with vLLM (plain prompt).
Used for the DPO-after-SFT pairs: the same sampling settings as src.build_dpo_data --track base
(temperature 1.0, no top-p/top-k cut, repetition penalty 1.0, 1,024 new tokens, same stop strings), but the
vLLM engine instead of batched HF generation (about 8.5 hours on the lab GPU).

modal volume put grpo-out study/ckpt/b2_sft_s1/final models/b2_sft_s1
modal run cloud/modal_sample.py --model b2_sft_s1 --limit 64          # timing check
modal run --detach cloud/modal_sample.py --model b2_sft_s1
modal volume get grpo-out samples/b2_sft_s1.jsonl data/study_dpo_sft/raw_samples.jsonl
python -m src.build_dpo_data --track base --from_samples data/study_dpo_sft/raw_samples.jsonl --out_dir data/study_dpo_sft
"""
from pathlib import Path

import modal

LOCAL = Path(__file__).resolve().parents[1]
PROJ = "/root/proj"

image = (
    modal.Image.debian_slim(python_version="3.12")
    .apt_install("build-essential", "git", "procps")
    .uv_pip_install("trl[vllm]==1.14.2", "datasets>=4.7", "accelerate>=1.4", "tensorboard", "huggingface_hub")
    .add_local_dir(LOCAL / "src", f"{PROJ}/src", copy=True, ignore=["__pycache__", "*.pyc"])
    .add_local_dir(LOCAL / "data" / "gsm8k", f"{PROJ}/data/gsm8k", copy=True)
)
app = modal.App("dpo-sampling", image=image)
vol = modal.Volume.from_name("grpo-out", create_if_missing=True)


@app.function(gpu=["H100", "A100-80GB", "L40S", "A100"], volumes={"/vol": vol}, timeout=3 * 60 * 60)
def sample_remote(model: str, k: int, limit: int):
    import json
    import os
    import sys
    import time

    os.environ["VLLM_USE_FLASHINFER_SAMPLER"] = "0"  # its JIT build needs nvcc, which this image does not have
    os.chdir(PROJ)
    sys.path.insert(0, PROJ)
    from vllm import LLM, SamplingParams

    from src.common import STOP_STRINGS, load_gsm8k, make_plain_prompt

    rows = [{"question": r["question"], "gold": r["gold"]} for r in load_gsm8k("train")]
    if limit:
        rows = rows[:limit]
    llm = LLM(model=f"/vol/models/{model}", dtype="bfloat16", max_model_len=2048, gpu_memory_utilization=0.9,
              seed=42)
    params = SamplingParams(n=k, temperature=1.0, top_p=1.0, repetition_penalty=1.0, max_tokens=1024,
                            stop=STOP_STRINGS, seed=42)
    t0 = time.time()
    outs = llm.generate([make_plain_prompt(r["question"]) for r in rows], params)
    secs = time.time() - t0
    tokens = sum(len(c.token_ids) for o in outs for c in o.outputs)
    capped = sum(c.finish_reason == "length" for o in outs for c in o.outputs)
    os.makedirs("/vol/samples", exist_ok=True)
    dest = f"/vol/samples/{model}{'_limit' + str(limit) if limit else ''}.jsonl"
    with open(dest, "w", encoding="utf-8") as f:
        for r, o in zip(rows, outs):
            f.write(json.dumps({**r, "completions": [c.text for c in o.outputs]}) + "\n")
    vol.commit()
    return {"questions": len(rows), "samples": len(rows) * k, "seconds": round(secs), "tokens": tokens,
            "mean_tokens": round(tokens / (len(rows) * k), 1), "hit_cap": capped, "file": dest}


@app.local_entrypoint()
def main(model: str, k: int = 8, limit: int = 0):
    print("SAMPLING_DONE", sample_remote.remote(model, k, limit))
