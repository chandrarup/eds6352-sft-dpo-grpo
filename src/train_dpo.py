"""Model 2: Direct Preference Optimization on chosen/rejected pairs sampled from the starting model.

python -m src.train_dpo --seed 1 --output study/ckpt/dpo_s1
python -m src.train_dpo --track base --seed 1 --output study/ckpt/b_dpo_s1

--track instruct : chat-message pairs from data/study_dpo, Qwen2.5-1.5B-Instruct (Part A)
--track base     : plain-string pairs from data/study_dpo_base, Qwen2.5-1.5B (Part B)
"""
import argparse

from datasets import load_dataset
from trl import DPOConfig, DPOTrainer

from src.common import BASE_MODEL, BASE_PT_MODEL, DATA, ROOT
from src.train_utils import train_and_record

parser = argparse.ArgumentParser()
parser.add_argument("--track", default="instruct", choices=["instruct", "base"])
parser.add_argument("--model", default=None, help="override the starting model path / hub id")
parser.add_argument("--epochs", type=float, default=2)
parser.add_argument("--lr", type=float, default=1e-6)
parser.add_argument("--beta", type=float, default=0.1)
parser.add_argument("--seed", type=int, default=1)
parser.add_argument("--max_steps", type=int, default=-1)
parser.add_argument("--limit", type=int, default=None, help="use only the first N pairs (dry runs)")
parser.add_argument("--pairs", default=None)
parser.add_argument("--sft_weight", type=float, default=0.0,
                    help="weight of an added log-likelihood term on the chosen answer (0 = plain DPO); the DPO + NLL "
                         "loss of Iterative Reasoning Preference Optimization, Pang et al. 2024, arXiv:2404.19733")
parser.add_argument("--output", default=str(ROOT / "study" / "ckpt" / "dpo_s1"))
args = parser.parse_args()

plain = args.track == "base"
model_path = args.model or (BASE_PT_MODEL if plain else BASE_MODEL)
pairs = args.pairs or str(DATA / ("study_dpo_base" if plain else "study_dpo") / "dpo_pairs.jsonl")

train = load_dataset("json", data_files=pairs, split="train")
if args.limit:
    train = train.select(range(args.limit))
if isinstance(train[0]["prompt"], str) != plain:
    raise SystemExit(f"{pairs} does not match --track {args.track} (string prompts are for the base track)")

config = DPOConfig(
    output_dir=args.output,
    num_train_epochs=args.epochs,
    max_steps=args.max_steps,
    learning_rate=args.lr,
    beta=args.beta,
    loss_type=["sigmoid", "sft"] if args.sft_weight else ["sigmoid"],
    loss_weights=[1.0, args.sft_weight] if args.sft_weight else None,
    lr_scheduler_type="cosine",
    warmup_steps=0.05,
    per_device_train_batch_size=4,   # 8 overflowed 96 GB into Windows shared memory
    gradient_accumulation_steps=16,  # effective batch 64
    bf16=True,
    gradient_checkpointing=True,
    max_length=1280 if plain else 1024,  # base track: prompt + answers of up to 1,024 tokens
    logging_steps=10,
    save_strategy="no",
    report_to="tensorboard",
    model_init_kwargs={"dtype": "bfloat16"},
    seed=args.seed,
    data_seed=args.seed,
)
trainer = DPOTrainer(model=model_path, args=config, train_dataset=train)
train_and_record(trainer, args.output, {"method": "dpo", "track": args.track, "model": model_path,
                                        "seed": args.seed, "lr": args.lr, "beta": args.beta, "pairs": len(train),
                                        "sft_weight": args.sft_weight, "pairs_file": pairs})
