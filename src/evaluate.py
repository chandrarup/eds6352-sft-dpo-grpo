"""Greedy evaluation: final-answer accuracy, format compliance and response length.

python -m src.evaluate --model models/Qwen2.5-1.5B-Instruct --name baseline
"""
import argparse
import json
from pathlib import Path

from src.common import ROOT, extract_answer, is_correct, load_eval_set, make_prompt
from src.generation import generate, load_model

parser = argparse.ArgumentParser()
parser.add_argument("--model", required=True)
parser.add_argument("--name", required=True)
parser.add_argument("--datasets", default="gsm8k,svamp,asdiv")
parser.add_argument("--out_root", default=str(ROOT / "study" / "eval"))
parser.add_argument("--limit", type=int, default=None)
parser.add_argument("--max_new_tokens", type=int, default=512)
parser.add_argument("--batch_size", type=int, default=128)
args = parser.parse_args()

out_dir = Path(args.out_root) / args.name
out_dir.mkdir(parents=True, exist_ok=True)
model, tok = load_model(args.model)

summary_path = out_dir / "summary.json"
summary = json.loads(summary_path.read_text()) if summary_path.exists() else {}
summary["model"] = args.model
for ds_name in args.datasets.split(","):
    rows = load_eval_set(ds_name)[: args.limit]
    comps = generate(model, tok, [make_prompt(r["question"]) for r in rows],
                     max_new_tokens=args.max_new_tokens, batch_size=args.batch_size, desc=ds_name)
    n_correct = n_fmt = n_tokens = n_words = 0
    with open(out_dir / f"{ds_name}_predictions.jsonl", "w", encoding="utf-8") as f:
        for r, c in zip(rows, comps):
            text = c[0]
            pred = extract_answer(text)
            ok = is_correct(pred, r["gold"])
            ntok = len(tok(text, add_special_tokens=False)["input_ids"])
            n_correct += ok
            n_fmt += "####" in text
            n_tokens += ntok
            n_words += len(text.split())
            f.write(json.dumps({**r, "pred": pred, "correct": ok, "n_tokens": ntok, "completion": text}) + "\n")
    n = len(rows)
    summary[ds_name] = {"accuracy": n_correct / n, "format_rate": n_fmt / n, "mean_tokens": n_tokens / n,
                        "mean_words": n_words / n, "n": n}
    print(f"[{args.name}] {ds_name}: acc={n_correct / n:.4f} format={n_fmt / n:.3f} "
          f"tokens={n_tokens / n:.0f} n={n}")
    summary_path.write_text(json.dumps(summary, indent=2))
