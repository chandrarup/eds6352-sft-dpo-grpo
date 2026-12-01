"""Build DPO preference pairs: sample K responses per GSM8K train question from the starting model,
chosen = correct final answer, rejected = incorrect final answer (same question).

python -m src.build_dpo_data --k 8                                   # Part A (Instruct, chat prompt)
python -m src.build_dpo_data --track base --k 8                      # Part B (base, plain prompt)

Base track: answers are sampled with the plain prompt and stop strings, cut where the solution ends
(truncate_completion) and labelled with the same rule as evaluation and the GRPO reward. The cut text is
what gets stored, so DPO never trains on the unrelated text a base model writes after its answer.
"""
import argparse
import json
import random
from pathlib import Path

import torch

from src.common import (BASE_MODEL, BASE_PT_MODEL, DATA, STOP_STRINGS, extract_answer, is_correct, load_gsm8k,
                        make_plain_prompt, make_prompt, truncate_completion)
from src.generation import generate, load_model

parser = argparse.ArgumentParser()
parser.add_argument("--track", default="instruct", choices=["instruct", "base"])
parser.add_argument("--k", type=int, default=8)
parser.add_argument("--temperature", type=float, default=None, help="default: 0.8 instruct, 1.0 base")
parser.add_argument("--max_new_tokens", type=int, default=None, help="default: 512 instruct, 1024 base")
parser.add_argument("--pairs_per_question", type=int, default=2)
parser.add_argument("--batch_size", type=int, default=None,
                    help="default: 512 instruct, 256 base (512 x 1,024 tokens runs out of GPU memory)")
parser.add_argument("--limit", type=int, default=None)
parser.add_argument("--out_dir", default=None)
parser.add_argument("--model", default=None, help="sample from this checkpoint instead of the starting model "
                                                  "(second-round pairs for the re-sampling experiment)")
parser.add_argument("--from_samples", default=None, help="jsonl of question/gold/completions already sampled "
                    "elsewhere (cloud/modal_sample.py, vLLM): skip generation, then cut, label and pair as usual")
args = parser.parse_args()

plain = args.track == "base"
temperature = args.temperature or (1.0 if plain else 0.8)
max_new_tokens = args.max_new_tokens or (1024 if plain else 512)
out = Path(args.out_dir or DATA / ("study_dpo_base" if plain else "study_dpo"))

random.seed(42)
torch.manual_seed(42)
out.mkdir(parents=True, exist_ok=True)
train = load_gsm8k("train")
rows = [{"question": r["question"], "gold": r["gold"]} for r in train][: args.limit]

prompt = make_plain_prompt if plain else make_prompt
if args.from_samples:
    raw = [json.loads(line) for line in open(args.from_samples, encoding="utf-8")]
    assert [r["question"] for r in raw] == [r["question"] for r in rows], "samples do not match the training split"
    samples = [r["completions"] for r in raw]
else:
    model, tok = load_model(args.model or (BASE_PT_MODEL if plain else BASE_MODEL))
    samples = generate(model, tok, [prompt(r["question"]) for r in rows], n=args.k, temperature=temperature,
                       max_new_tokens=max_new_tokens, batch_size=args.batch_size or (256 if plain else 512),
                       desc="sampling",
                       stop_strings=STOP_STRINGS if plain else None,
                       # base track: plain samples from the model, like GRPO's own sampling (no repetition penalty)
                       repetition_penalty=1.0 if plain else 1.1)  # 1.1 reproduces the Part A pairs
if plain:
    # cut each answer where the solution ends; drop leading whitespace so prompt + answer tokenizes with the
    # prompt as an exact prefix (the prompt ends in a newline)
    samples = [[truncate_completion(c).strip() for c in comps] for comps in samples]

stats = {"track": args.track, "temperature": temperature, "max_new_tokens": max_new_tokens,
         "questions": len(rows), "all_correct": 0, "all_wrong": 0, "mixed": 0, "pairs": 0, "empty": 0}
n_correct = 0
with open(out / "dpo_samples.jsonl", "w", encoding="utf-8") as fs, \
        open(out / "dpo_pairs.jsonl", "w", encoding="utf-8") as fp:
    for r, comps in zip(rows, samples):
        labels = [is_correct(extract_answer(c), r["gold"]) for c in comps]
        n_correct += sum(labels)
        stats["empty"] += sum(not c for c in comps)
        fs.write(json.dumps({**r, "completions": comps, "correct": labels}) + "\n")
        good = sorted({c for c, ok in zip(comps, labels) if ok and c})
        bad = sorted({c for c, ok in zip(comps, labels) if not ok and c})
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
            if plain:
                pair = {"prompt": make_plain_prompt(r["question"]), "chosen": good[i], "rejected": bad[i]}
            else:
                pair = {"prompt": make_prompt(r["question"]),
                        "chosen": [{"role": "assistant", "content": good[i]}],
                        "rejected": [{"role": "assistant", "content": bad[i]}]}
            fp.write(json.dumps(pair) + "\n")
            stats["pairs"] += 1

stats["sample_accuracy"] = n_correct / (len(rows) * args.k)
print(json.dumps(stats, indent=2))
(out / "dpo_stats.json").write_text(json.dumps(stats, indent=2))
