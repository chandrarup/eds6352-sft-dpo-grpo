"""Model 3: GRPO with answer-correctness reward (1 if final answer matches gold, else 0).

python -m src.train_grpo --seed 1 --output study/ckpt/grpo_s1
"""
import argparse
import json
from pathlib import Path

from trl import GRPOConfig, GRPOTrainer

from src.common import BASE_MODEL, ROOT, extract_answer, is_correct, load_gsm8k, make_prompt
from src.train_utils import train_and_record

parser = argparse.ArgumentParser()
parser.add_argument("--epochs", type=float, default=1)
parser.add_argument("--lr", type=float, default=1e-6)
parser.add_argument("--num_generations", type=int, default=8)
parser.add_argument("--seed", type=int, default=1)
parser.add_argument("--max_steps", type=int, default=-1)
parser.add_argument("--output", default=str(ROOT / "study" / "ckpt" / "grpo_s1"))
args = parser.parse_args()

train = load_gsm8k("train").map(
    lambda x: {"prompt": make_prompt(x["question"])}, remove_columns=["question", "answer"]
)

# groups of num_generations answers to the same prompt: count all-correct / all-wrong / mixed
group_stats = {"all_correct": 0, "all_wrong": 0, "mixed": 0}


def correctness_reward(prompts, completions, gold, **kwargs):
    rewards = [float(is_correct(extract_answer(c[0]["content"]), g)) for c, g in zip(completions, gold)]
    k = args.num_generations
    for i in range(0, len(rewards) - k + 1, k):
        if all(p == prompts[i] for p in prompts[i:i + k]):
            s = sum(rewards[i:i + k])
            group_stats["all_correct" if s == k else "all_wrong" if s == 0 else "mixed"] += 1
    return rewards


config = GRPOConfig(
    output_dir=args.output,
    num_train_epochs=args.epochs,
    max_steps=args.max_steps,
    learning_rate=args.lr,
    lr_scheduler_type="constant_with_warmup",
    warmup_steps=0.02,
    per_device_train_batch_size=16,  # completions per micro-batch (= 2 prompts x 8 generations)
    gradient_accumulation_steps=8,   # 16 prompts x 8 generations = 128 completions per update
    num_generations=args.num_generations,
    max_completion_length=512,
    temperature=1.0,
    beta=0.04,                       # KL to reference (base) model
    loss_type="dapo",
    bf16=True,
    gradient_checkpointing=True,
    logging_steps=5,
    save_strategy="steps",
    save_steps=50,
    save_total_limit=1,
    report_to="tensorboard",
    log_completions=False,
    model_init_kwargs={"dtype": "bfloat16"},
    seed=args.seed,
    data_seed=args.seed,
)
trainer = GRPOTrainer(model=BASE_MODEL, reward_funcs=correctness_reward, args=config, train_dataset=train)
train_and_record(trainer, args.output, {"method": "grpo", "seed": args.seed, "lr": args.lr,
                                        "group_stats": group_stats})
(Path(args.output) / "group_stats.json").write_text(json.dumps(group_stats, indent=2))
