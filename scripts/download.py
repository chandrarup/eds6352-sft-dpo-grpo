"""Download datasets and base model into the project folder (data/ and models/)."""
import argparse
from pathlib import Path

from datasets import load_dataset
from huggingface_hub import snapshot_download

ROOT = Path(__file__).resolve().parents[1]

parser = argparse.ArgumentParser()
parser.add_argument("--model", default="Qwen/Qwen2.5-1.5B-Instruct")
args = parser.parse_args()

data_dir = ROOT / "data"
data_dir.mkdir(exist_ok=True)

for name, repo, config in [
    ("gsm8k", "openai/gsm8k", "main"),
    ("svamp", "ChilleD/SVAMP", None),
    ("asdiv", "EleutherAI/asdiv", None),
]:
    ds = load_dataset(repo, config)
    ds.save_to_disk(str(data_dir / name))
    print(name, {k: len(v) for k, v in ds.items()}, ds[list(ds.keys())[0]].column_names)

model_dir = ROOT / "models" / args.model.split("/")[-1]
snapshot_download(args.model, local_dir=str(model_dir), allow_patterns=["*.json", "*.safetensors", "*.txt", "*.model"])
print("model ->", model_dir)
