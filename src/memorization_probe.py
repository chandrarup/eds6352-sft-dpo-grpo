"""Memorization probe: has the untuned model seen the benchmark questions before?

python -m src.memorization_probe --model models/Qwen2.5-1.5B --name b_base

For each question, the model gets the first half of the words (no instruction, no template) and continues
greedily. If it had memorized the question, it would reproduce the second half. Two further signals:
  loss      : mean per-token negative log-likelihood of the whole question text (lower = more familiar)
Reported per set: GSM8K train (500 random questions), our GSM8K validation split (500, part of the official
train split but never used in our training), GSM8K test (500), SVAMP (300), ASDiv (500).
  exact       share of questions whose second half is reproduced word for word
  prefix      mean share of the second half's words reproduced before the first mismatch
  first5      share where the first five continued words match
"""
import argparse
import json
import random

import torch

from src.common import ROOT, load_eval_set, load_gsm8k
from src.generation import generate, load_model

parser = argparse.ArgumentParser()
parser.add_argument("--model", required=True)
parser.add_argument("--name", required=True)
parser.add_argument("--n", type=int, default=500)
parser.add_argument("--seed", type=int, default=0)
args = parser.parse_args()

rng = random.Random(args.seed)


def sample(rows):
    qs = sorted({r["question"].strip() for r in rows})
    rng.shuffle(qs)
    return qs[: args.n]


sets = {"gsm8k_train": sample(load_gsm8k("train")), "gsm8k_validation": sample(load_gsm8k("validation")),
        "gsm8k_test": sample(load_eval_set("gsm8k")),
        "svamp": sample(load_eval_set("svamp")), "asdiv": sample(load_eval_set("asdiv"))}
model, tok = load_model(args.model)


@torch.inference_mode()
def mean_loss(texts, batch=64):
    out = []
    tok.padding_side = "right"
    for s in range(0, len(texts), batch):
        enc = tok(texts[s : s + batch], return_tensors="pt", padding=True).to(model.device)
        logits = model(**enc).logits[:, :-1].float()
        labels = enc["input_ids"][:, 1:]
        mask = enc["attention_mask"][:, 1:].float()
        nll = torch.nn.functional.cross_entropy(logits.transpose(1, 2), labels, reduction="none")
        out += ((nll * mask).sum(1) / mask.sum(1)).tolist()
    tok.padding_side = "left"
    return out


summary = {"model": args.model, "n_requested": args.n, "seed": args.seed}
out_dir = ROOT / "study" / "memorization" / args.name
out_dir.mkdir(parents=True, exist_ok=True)
for name, qs in sets.items():
    halves = []
    for q in qs:
        w = q.split()
        halves.append((" ".join(w[: len(w) // 2]), w[len(w) // 2 :]))
    comps = generate(model, tok, [h[0] for h in halves], max_new_tokens=160, batch_size=128, desc=name)
    losses = mean_loss(qs)
    exact = first5 = 0
    prefix = []
    with open(out_dir / f"{name}.jsonl", "w", encoding="utf-8") as f:
        for (head, tail), c, q, loss in zip(halves, comps, qs, losses):
            got = c[0].split()
            k = 0
            while k < len(tail) and k < len(got) and got[k] == tail[k]:
                k += 1
            exact += k == len(tail)
            first5 += k >= min(5, len(tail))
            prefix.append(k / len(tail))
            f.write(json.dumps({"head": head, "tail": " ".join(tail), "continuation": c[0][:600], "matched_words": k,
                                "loss": loss}) + "\n")
    n = len(qs)
    summary[name] = {"n": n, "exact": exact / n, "first5": first5 / n, "prefix": sum(prefix) / n,
                     "loss": sum(losses) / n}
    print(f"[{args.name}] {name}: n={n} exact={exact / n:.4f} first5={first5 / n:.4f} prefix={sum(prefix) / n:.4f} "
          f"loss={sum(losses) / n:.3f}", flush=True)
(out_dir / "summary.json").write_text(json.dumps(summary, indent=2))
