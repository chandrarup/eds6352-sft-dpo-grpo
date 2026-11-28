"""Model 1: Supervised fine-tuning on GSM8K question + gold reasoning/answer (90% train split).

python -m src.train_sft --seed 1 --lr 5e-6 --epochs 2 --output study/ckpt/sft_s1
python -m src.train_sft --track base --seed 1 --lr 1e-5 --epochs 2 --output study/ckpt/b_sft_s1

--track instruct : chat messages, Qwen2.5-1.5B-Instruct (Part A)
--track base     : plain-text prompt + solution strings, Qwen2.5-1.5B (Part B). TRL appends the EOS token
                   to string completions, so the model learns to stop after '#### <number>'.
"""
import argparse

from trl import SFTConfig, SFTTrainer

from src.common import (BASE_MODEL, BASE_PT_MODEL, ROOT, clean_gsm8k_solution, load_gsm8k, make_plain_prompt,
                        make_prompt)
from src.train_utils import train_and_record

parser = argparse.ArgumentParser()
parser.add_argument("--track", default="instruct", choices=["instruct", "base"])
parser.add_argument("--model", default=None, help="override the starting model path / hub id")
parser.add_argument("--epochs", type=float, default=3)
parser.add_argument("--lr", type=float, default=1e-5)
parser.add_argument("--seed", type=int, default=1)
parser.add_argument("--max_steps", type=int, default=-1)
parser.add_argument("--limit", type=int, default=None, help="use only the first N questions (dry runs)")
parser.add_argument("--save_epochs", action="store_true", help="save a checkpoint at every epoch (for the sweep)")
parser.add_argument("--data", default=None, help="jsonl of prompt/completion rows to train on instead of the GSM8K "
                    "reference solutions (base track), e.g. data/study_selfgen/sft_correct.jsonl")
parser.add_argument("--output", default=str(ROOT / "study" / "ckpt" / "sft_s1"))
args = parser.parse_args()

plain = args.track == "base"
model_path = args.model or (BASE_PT_MODEL if plain else BASE_MODEL)

if args.data:
    from datasets import load_dataset

    if not plain:
        raise SystemExit("--data is for the base track")
    train = load_dataset("json", data_files=args.data, split="train")
else:
    train = load_gsm8k("train")
if args.limit:
    train = train.select(range(args.limit))
if args.data:
    pass
elif plain:
    fmt = lambda x: {"prompt": make_plain_prompt(x["question"]), "completion": clean_gsm8k_solution(x["answer"])}
else:
    fmt = lambda x: {"prompt": make_prompt(x["question"]),
                     "completion": [{"role": "assistant", "content": clean_gsm8k_solution(x["answer"])}]}
if not args.data:
    train = train.map(fmt, remove_columns=["question", "answer", "gold"])

config = SFTConfig(
    output_dir=args.output,
    num_train_epochs=args.epochs,
    max_steps=args.max_steps,
    learning_rate=args.lr,
    lr_scheduler_type="cosine",
    warmup_steps=0.03,
    per_device_train_batch_size=16,
    gradient_accumulation_steps=4,  # effective batch 64
    bf16=True,
    gradient_checkpointing=True,
    max_length=1024,
    completion_only_loss=True,
    logging_steps=10,
    save_strategy="epoch" if args.save_epochs else "no",
    save_only_model=True,
    report_to="tensorboard",
    model_init_kwargs={"dtype": "bfloat16"},
    seed=args.seed,
    data_seed=args.seed,
)
trainer = SFTTrainer(model=model_path, args=config, train_dataset=train)
train_and_record(trainer, args.output, {"method": "sft", "track": args.track, "model": model_path,
                                        "seed": args.seed, "lr": args.lr, "epochs": args.epochs,
                                        "data": args.data or "gsm8k reference solutions", "rows": len(train)})
