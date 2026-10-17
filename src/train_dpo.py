"""Model 2: Direct Preference Optimization on chosen/rejected pairs sampled from the base model.

python -m src.train_dpo --seed 1 --output study/ckpt/dpo_s1
"""
import argparse

from datasets import load_dataset
from trl import DPOConfig, DPOTrainer

from src.common import BASE_MODEL, DATA, ROOT
from src.train_utils import train_and_record

parser = argparse.ArgumentParser()
parser.add_argument("--epochs", type=float, default=2)
parser.add_argument("--lr", type=float, default=1e-6)
parser.add_argument("--beta", type=float, default=0.1)
parser.add_argument("--seed", type=int, default=1)
parser.add_argument("--max_steps", type=int, default=-1)
parser.add_argument("--pairs", default=str(DATA / "study_dpo" / "dpo_pairs.jsonl"))
parser.add_argument("--output", default=str(ROOT / "study" / "ckpt" / "dpo_s1"))
args = parser.parse_args()

train = load_dataset("json", data_files=args.pairs, split="train")

config = DPOConfig(
    output_dir=args.output,
    num_train_epochs=args.epochs,
    max_steps=args.max_steps,
    learning_rate=args.lr,
    beta=args.beta,
    lr_scheduler_type="cosine",
    warmup_steps=0.05,
    per_device_train_batch_size=4,   # 8 overflowed 96 GB into Windows shared memory
    gradient_accumulation_steps=16,  # effective batch 64
    bf16=True,
    gradient_checkpointing=True,
    max_length=1024,
    logging_steps=10,
    save_strategy="no",
    report_to="tensorboard",
    model_init_kwargs={"dtype": "bfloat16"},
    seed=args.seed,
    data_seed=args.seed,
)
trainer = DPOTrainer(model=BASE_MODEL, args=config, train_dataset=train)
train_and_record(trainer, args.output, {"method": "dpo", "seed": args.seed, "lr": args.lr, "beta": args.beta,
                                        "pairs": len(train)})
