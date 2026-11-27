"""Secondary evaluation with sampling (the primary one, src.evaluate, is greedy).

python -m src.evaluate_sampled --model models/Qwen2.5-1.5B --name b_base --template plain

For every question, draw K answers at the given temperature (no repetition penalty) and report
  sampled   : share of all sampled answers that are correct (how good a typical random attempt is)
  vote      : share of questions where the most common final number among the K answers is correct
              (self-consistency / majority vote)
  any       : share of questions where at least one of the K answers is correct
The same K, temperature, seed, prompt and answer reader are used for every system.
"""
import argparse
import json
from collections import Counter
from pathlib import Path

import torch

from src.common import (ROOT, STOP_STRINGS, extract_answer, is_correct, load_eval_set, make_plain_prompt,
                        make_prompt, truncate_completion)
from src.generation import generate, load_model

parser = argparse.ArgumentParser()
parser.add_argument("--model", required=True)
parser.add_argument("--name", required=True)
parser.add_argument("--datasets", default="gsm8k")
parser.add_argument("--template", default="plain", choices=["chat", "plain"])
parser.add_argument("--k", type=int, default=8)
parser.add_argument("--temperature", type=float, default=1.0)
parser.add_argument("--max_new_tokens", type=int, default=1024)
parser.add_argument("--seed", type=int, default=0)
parser.add_argument("--limit", type=int, default=None)
parser.add_argument("--batch_size", type=int, default=256)
parser.add_argument("--out_root", default=str(ROOT / "study" / "eval_sampled"))
args = parser.parse_args()

plain = args.template == "plain"
out_dir = Path(args.out_root) / args.name
out_dir.mkdir(parents=True, exist_ok=True)
model, tok = load_model(args.model)
summary_path = out_dir / "summary.json"
summary = json.loads(summary_path.read_text()) if summary_path.exists() else {}
summary.update(model=args.model, template=args.template, k=args.k, temperature=args.temperature,
               max_new_tokens=args.max_new_tokens, seed=args.seed)

for ds_name in args.datasets.split(","):
    torch.manual_seed(args.seed)
    rows = load_eval_set(ds_name)[: args.limit]
    prompts = [make_plain_prompt(r["question"]) if plain else make_prompt(r["question"]) for r in rows]
    comps = generate(model, tok, prompts, n=args.k, temperature=args.temperature,
                     max_new_tokens=args.max_new_tokens, batch_size=args.batch_size, desc=ds_name,
                     stop_strings=STOP_STRINGS if plain else None, repetition_penalty=1.0)
    n_sampled = n_vote = n_any = 0
    with open(out_dir / f"{ds_name}_samples.jsonl", "w", encoding="utf-8") as f:
        for r, cs in zip(rows, comps):
            preds = [extract_answer(truncate_completion(c) if plain else c) for c in cs]
            oks = [is_correct(p, r["gold"]) for p in preds]
            counted = Counter(p for p in preds if p is not None)
            vote = counted.most_common(1)[0][0] if counted else None
            n_sampled += sum(oks)
            n_vote += is_correct(vote, r["gold"])
            n_any += any(oks)
            f.write(json.dumps({"id": r["id"], "gold": r["gold"], "preds": preds, "correct": oks, "vote": vote}) + "\n")
    n = len(rows)
    summary[ds_name] = {"sampled": n_sampled / (n * args.k), "vote": n_vote / n, "any": n_any / n, "n": n}
    print(f"[{args.name}] {ds_name}: sampled={n_sampled / (n * args.k):.4f} vote={n_vote / n:.4f} "
          f"any={n_any / n:.4f} k={args.k} T={args.temperature} n={n}")
    summary_path.write_text(json.dumps(summary, indent=2))
