"""Model 1: Supervised fine-tuning on GSM8K question + gold reasoning/answer (90% train split).

python -m src.train_sft --seed 1 --lr 5e-6 --epochs 2 --output study/ckpt/sft_s1
"""
import argparse

from trl import SFTConfig, SFTTrainer

from src.common import BASE_MODEL, ROOT, clean_gsm8k_solution, load_gsm8k, make_prompt
from src.train_utils import train_and_record

parser = argparse.ArgumentParser()
parser.add_argument("--epochs", type=float, default=3)
parser.add_argument("--lr", type=float, default=1e-5)
parser.add_argument("--seed", type=int, default=1)
parser.add_argument("--max_steps", type=int, default=-1)
parser.add_argument("--save_epochs", action="store_true", help="save a checkpoint at every epoch (for the sweep)")
parser.add_argument("--output", default=str(ROOT / "study" / "ckpt" / "sft_s1"))
args = parser.parse_args()

train = load_gsm8k("train").map(
    lambda x: {
        "prompt": make_prompt(x["question"]),
        "completion": [{"role": "assistant", "content": clean_gsm8k_solution(x["answer"])}],
    },
    remove_columns=["question", "answer", "gold"],
)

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
trainer = SFTTrainer(model=BASE_MODEL, args=config, train_dataset=train)
train_and_record(trainer, args.output, {"method": "sft", "seed": args.seed, "lr": args.lr, "epochs": args.epochs})
