"""Greedy evaluation: final-answer accuracy, format compliance and response length.

python -m src.evaluate --model models/Qwen2.5-1.5B-Instruct --name baseline
python -m src.evaluate --model models/Qwen2.5-1.5B --name base_pt --template plain   # base-model track

--template chat  : system + user chat messages (Instruct track)
--template plain : plain-text "Question: ... Answer:" prompt, stop strings, completion truncated after the
                   final-answer line (base-model track; base models do not know the chat markers)
strict_accuracy counts an answer only when it is given in the requested '#### <number>' form.
"""
import argparse
import json
import re
from pathlib import Path

from src.common import (ROOT, STOP_STRINGS, extract_answer, is_correct, load_eval_set, make_plain_prompt,
                        make_prompt, truncate_completion)
from src.generation import generate, load_model

parser = argparse.ArgumentParser()
parser.add_argument("--model", required=True)
parser.add_argument("--name", required=True)
parser.add_argument("--datasets", default="gsm8k,svamp,asdiv")
parser.add_argument("--template", default="chat", choices=["chat", "plain"])
parser.add_argument("--out_root", default=str(ROOT / "study" / "eval"))
parser.add_argument("--limit", type=int, default=None)
parser.add_argument("--max_new_tokens", type=int, default=512)  # Part A used 512; Part B runs use 1024
parser.add_argument("--repetition_penalty", type=float, default=1.0)  # 1.1 = the original Part A setting
parser.add_argument("--batch_size", type=int, default=128)
args = parser.parse_args()

plain = args.template == "plain"
out_dir = Path(args.out_root) / args.name
out_dir.mkdir(parents=True, exist_ok=True)
model, tok = load_model(args.model)

summary_path = out_dir / "summary.json"
summary = json.loads(summary_path.read_text()) if summary_path.exists() else {}
summary["model"] = args.model
summary["template"] = args.template
summary["max_new_tokens"] = args.max_new_tokens
summary["repetition_penalty"] = args.repetition_penalty
for ds_name in args.datasets.split(","):
    rows = load_eval_set(ds_name)[: args.limit]
    prompts = [make_plain_prompt(r["question"]) if plain else make_prompt(r["question"]) for r in rows]
    comps = generate(model, tok, prompts, max_new_tokens=args.max_new_tokens, batch_size=args.batch_size,
                     desc=ds_name, stop_strings=STOP_STRINGS if plain else None,
                     repetition_penalty=args.repetition_penalty)
    n_correct = n_strict = n_fmt = n_tokens = n_words = n_cap = 0
    with open(out_dir / f"{ds_name}_predictions.jsonl", "w", encoding="utf-8") as f:
        for r, c in zip(rows, comps):
            raw = c[0]
            text = truncate_completion(raw) if plain else raw
            pred = extract_answer(text)
            ok = is_correct(pred, r["gold"])
            has_fmt = "####" in text
            ntok_raw = len(tok(raw, add_special_tokens=False)["input_ids"])
            ntok = len(tok(text, add_special_tokens=False)["input_ids"])
            n_correct += ok
            n_strict += ok and has_fmt
            n_fmt += has_fmt
            n_tokens += ntok
            n_words += len(text.split())
            n_cap += ntok_raw >= args.max_new_tokens - 2
            row = {**r, "pred": pred, "correct": ok, "n_tokens": ntok, "completion": text}
            if plain and raw != text:
                row["raw_completion"] = raw
            f.write(json.dumps(row) + "\n")
    n = len(rows)
    summary[ds_name] = {"accuracy": n_correct / n, "strict_accuracy": n_strict / n, "format_rate": n_fmt / n,
                        "mean_tokens": n_tokens / n, "mean_words": n_words / n, "hit_max_tokens": n_cap / n, "n": n}
    print(f"[{args.name}] {ds_name}: acc={n_correct / n:.4f} strict={n_strict / n:.4f} format={n_fmt / n:.3f} "
          f"tokens={n_tokens / n:.0f} hit_max={n_cap / n:.3f} n={n}")
    summary_path.write_text(json.dumps(summary, indent=2))
