"""Download the datasets and the starting model into the project folder (data/ and models/).

python scripts/download.py                                   # Qwen2.5-1.5B (base), used for every result in the report
python scripts/download.py --model Qwen/Qwen2.5-1.5B-Instruct  # the instruct model of the first, dropped setup

Anything already on disk is skipped, so the script can run again safely.
"""
import argparse
from pathlib import Path

from datasets import load_dataset
from huggingface_hub import snapshot_download

ROOT = Path(__file__).resolve().parents[1]

parser = argparse.ArgumentParser()
parser.add_argument("--model", default="Qwen/Qwen2.5-1.5B")
args = parser.parse_args()

data_dir = ROOT / "data"
data_dir.mkdir(exist_ok=True)

for name, repo, config in [
    ("gsm8k", "openai/gsm8k", "main"),   # Cobbe et al. 2021
    ("svamp", "ChilleD/SVAMP", None),    # Patel et al. 2021
    ("asdiv", "EleutherAI/asdiv", None),  # Miao et al. 2020
]:
    dest = data_dir / name
    if (dest / "dataset_dict.json").exists():
        print(f"{name}: already in {dest}")
        continue
    ds = load_dataset(repo, config)
    ds.save_to_disk(str(dest))
    print(name, {k: len(v) for k, v in ds.items()}, ds[list(ds.keys())[0]].column_names)

model_dir = ROOT / "models" / args.model.split("/")[-1]
if (model_dir / "config.json").exists():
    print("model: already in", model_dir)
else:
    snapshot_download(args.model, local_dir=str(model_dir),
                      allow_patterns=["*.json", "*.safetensors", "*.txt", "*.model"])
    print("model ->", model_dir)
