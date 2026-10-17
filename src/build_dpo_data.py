"""Build DPO preference pairs: sample K responses per GSM8K train question from the BASE model,
chosen = correct final answer, rejected = incorrect final answer (same question).

python -m src.build_dpo_data --k 8
"""
import argparse
import json
import random
from pathlib import Path

import torch

from src.common import BASE_MODEL, DATA, extract_answer, is_correct, load_gsm8k, make_prompt
from src.generation import generate, load_model

parser = argparse.ArgumentParser()
parser.add_argument("--k", type=int, default=8)
parser.add_argument("--temperature", type=float, default=0.8)
parser.add_argument("--pairs_per_question", type=int, default=2)
parser.add_argument("--batch_size", type=int, default=512)
parser.add_argument("--limit", type=int, default=None)
parser.add_argument("--out_dir", default=str(DATA / "study_dpo"))
args = parser.parse_args()

random.seed(42)
torch.manual_seed(42)
out = Path(args.out_dir)
out.mkdir(parents=True, exist_ok=True)
train = load_gsm8k("train")
rows = [{"question": r["question"], "gold": r["gold"]} for r in train][: args.limit]

model, tok = load_model(BASE_MODEL)
samples = generate(model, tok, [make_prompt(r["question"]) for r in rows], n=args.k,
                   temperature=args.temperature, max_new_tokens=512, batch_size=args.batch_size, desc="sampling")

stats = {"questions": len(rows), "all_correct": 0, "all_wrong": 0, "mixed": 0, "pairs": 0}
with open(out / "dpo_samples.jsonl", "w", encoding="utf-8") as fs, \
        open(out / "dpo_pairs.jsonl", "w", encoding="utf-8") as fp:
    for r, comps in zip(rows, samples):
        labels = [is_correct(extract_answer(c), r["gold"]) for c in comps]
        fs.write(json.dumps({**r, "completions": comps, "correct": labels}) + "\n")
        good = list({c for c, ok in zip(comps, labels) if ok})
        bad = list({c for c, ok in zip(comps, labels) if not ok})
        if not bad:
            stats["all_correct"] += 1
            continue
        if not good:
            stats["all_wrong"] += 1
            continue
        stats["mixed"] += 1
        random.shuffle(good)
        random.shuffle(bad)
        for i in range(min(args.pairs_per_question, len(good), len(bad))):
            fp.write(json.dumps({
                "prompt": make_prompt(r["question"]),
                "chosen": [{"role": "assistant", "content": good[i]}],
                "rejected": [{"role": "assistant", "content": bad[i]}],
            }) + "\n")
            stats["pairs"] += 1

stats["sample_accuracy"] = sum(
    sum(json.loads(l)["correct"]) for l in open(out / "dpo_samples.jsonl", encoding="utf-8")
) / (len(rows) * args.k)
print(json.dumps(stats, indent=2))
(out / "dpo_stats.json").write_text(json.dumps(stats, indent=2))
