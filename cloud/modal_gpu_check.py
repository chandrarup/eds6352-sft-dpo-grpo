"""Check that Modal can start an H100 for this account: prints the GPU it got and how long the start took.

modal run cloud/modal_gpu_check.py
"""
import subprocess
import time

import modal

app = modal.App("gpu-check")


@app.function(gpu="H100", timeout=180)
def probe():
    return subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader"],
                          capture_output=True, text=True).stdout.strip()


@app.local_entrypoint()
def main():
    start = time.time()
    print("GPU:", probe.remote())
    print(f"Time from request to result: {time.time() - start:.0f} s")
