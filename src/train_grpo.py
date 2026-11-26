"""Model 3: GRPO with answer-correctness reward (1 if final answer matches gold, else 0).

python -m src.train_grpo --seed 1 --output study/ckpt/grpo_s1                                  # Part A
python -m src.train_grpo --track base --use_vllm --seed 1 --output study/ckpt/b_grpo_s1        # Part B
python -m src.train_grpo --track base --use_vllm --reward random --output study/ckpt/b_grpo_random   # Control 1
python -m src.train_grpo --track instruct --settings b --use_vllm --output study/ckpt/c2_grpo  # Control 2

--track    : instruct = chat prompt, Qwen2.5-1.5B-Instruct; base = plain prompt, Qwen2.5-1.5B
--settings : a  = Part A (KL 0.04, 16 questions per update, 512 tokens, 1 epoch)
             b  = Part B (KL 0.0001, 32 questions per update, 1,024 tokens, 1 epoch); default for --track base
             b2 = Part B, larger (KL 0.0001, 64 questions per update, 1,024 tokens, 2 epochs)
--stress   : smoke test only: force every answer to the token cap to expose out-of-memory errors early
--reward   : correct = 1/0 on the final number; random = coin flip (correctness is still logged, weight 0)

The base model rarely emits an end-of-text token, so base-track sampling needs stop strings. TRL can only
pass them through vLLM (Linux); without --use_vllm the base track is for short local dry runs only.
"""
import argparse
import json
import random
from pathlib import Path

from trl import GRPOConfig, GRPOTrainer

from src.common import (BASE_MODEL, BASE_PT_MODEL, ROOT, STOP_STRINGS, load_gsm8k, make_plain_prompt, make_prompt,
                        score_completion)
from src.train_utils import train_and_record

# One name per full configuration, so every Part B run (3 seeds and both controls) gets identical settings
# from a single flag. Both Part B options take 210 updates; the smoke test's measured cost picks one.
SETTINGS = {"a": dict(beta=0.04, prompts_per_update=16, max_completion_length=512, epochs=1),
            "b": dict(beta=1e-4, prompts_per_update=32, max_completion_length=1024, epochs=1),
            "b2": dict(beta=1e-4, prompts_per_update=64, max_completion_length=1024, epochs=2)}

parser = argparse.ArgumentParser()
parser.add_argument("--track", default="instruct", choices=["instruct", "base"])
parser.add_argument("--settings", default=None, choices=list(SETTINGS))
parser.add_argument("--stress", action="store_true")
parser.add_argument("--model", default=None, help="override the starting model path / hub id")
parser.add_argument("--reward", default="correct", choices=["correct", "random"])
parser.add_argument("--epochs", type=float, default=None)
parser.add_argument("--beta", type=float, default=None)
parser.add_argument("--prompts_per_update", type=int, default=None)
parser.add_argument("--max_completion_length", type=int, default=None)
parser.add_argument("--micro_batch", type=int, default=16, help="completions per forward/backward pass")
parser.add_argument("--lr", type=float, default=1e-6)
parser.add_argument("--num_generations", type=int, default=8)
parser.add_argument("--seed", type=int, default=1)
parser.add_argument("--max_steps", type=int, default=-1)
parser.add_argument("--limit", type=int, default=None, help="use only the first N questions (dry runs)")
parser.add_argument("--save_steps", type=int, default=50)
parser.add_argument("--save_total_limit", type=int, default=1)
parser.add_argument("--use_vllm", action="store_true")
parser.add_argument("--vllm_mem", type=float, default=0.25, help="share of GPU memory reserved for vLLM")
parser.add_argument("--output", default=str(ROOT / "study" / "ckpt" / "grpo_s1"))
args = parser.parse_args()

plain = args.track == "base"
s = SETTINGS[args.settings or ("b" if plain else "a")]
epochs = args.epochs if args.epochs is not None else s["epochs"]
beta = args.beta if args.beta is not None else s["beta"]
prompts_per_update = args.prompts_per_update or s["prompts_per_update"]
max_len = args.max_completion_length or s["max_completion_length"]
model_path = args.model or (BASE_PT_MODEL if plain else BASE_MODEL)
k = args.num_generations
accum, rem = divmod(prompts_per_update * k, args.micro_batch)
if rem or args.micro_batch % k:
    raise SystemExit("micro_batch must be a multiple of num_generations and divide prompts_per_update * num_generations")
if plain and not args.use_vllm:
    print("WARNING: base track without vLLM has no stop strings; answers run to the token cap. Dry runs only.")

train = load_gsm8k("train")
if args.limit:
    train = train.select(range(args.limit))
prompt = make_plain_prompt if plain else make_prompt
train = train.map(lambda x: {"prompt": prompt(x["question"])}, remove_columns=["question", "answer"])

# groups of num_generations answers to the same prompt: count all-correct / all-wrong / mixed
group_stats = {"all_correct": 0, "all_wrong": 0, "mixed": 0, "completions": 0, "hit_cap": 0}
coin = random.Random(1000 + args.seed)


def _text(c):
    return c if isinstance(c, str) else c[0]["content"]


def correctness_reward(prompts, completions, gold, completion_ids=None, log_metric=None, **kwargs):
    rewards = [float(score_completion(_text(c), g, plain)) for c, g in zip(completions, gold)]
    for i in range(0, len(rewards) - k + 1, k):
        if all(p == prompts[i] for p in prompts[i:i + k]):
            t = sum(rewards[i:i + k])
            group_stats["all_correct" if t == k else "all_wrong" if t == 0 else "mixed"] += 1
    if completion_ids is not None:
        capped = sum(len(ids) >= max_len for ids in completion_ids)
        group_stats["completions"] += len(completion_ids)
        group_stats["hit_cap"] += capped
        if log_metric is not None:
            log_metric("completions/hit_cap_ratio", capped / len(completion_ids))
    return rewards


def random_reward(prompts, completions, **kwargs):
    return [float(coin.random() < 0.5) for _ in completions]


if args.reward == "random":
    reward_funcs, reward_weights = [random_reward, correctness_reward], [1.0, 0.0]
else:
    reward_funcs, reward_weights = [correctness_reward], [1.0]

vllm_kwargs = {}
if args.use_vllm:
    vllm_kwargs = dict(use_vllm=True, vllm_mode="colocate", vllm_gpu_memory_utilization=args.vllm_mem,
                       vllm_max_model_length=max_len + 1024)
    if args.stress:
        vllm_kwargs["generation_kwargs"] = {"min_tokens": max_len}
    elif plain:
        vllm_kwargs["generation_kwargs"] = {"stop": STOP_STRINGS}

config = GRPOConfig(
    output_dir=args.output,
    num_train_epochs=epochs,
    max_steps=args.max_steps,
    learning_rate=args.lr,
    lr_scheduler_type="constant_with_warmup",
    warmup_steps=0.02,
    per_device_train_batch_size=args.micro_batch,  # completions per micro-batch
    gradient_accumulation_steps=accum,             # prompts_per_update x num_generations completions per update
    num_generations=k,
    max_completion_length=max_len,
    temperature=1.0,
    repetition_penalty=1.0,                        # sample from the policy itself
    beta=beta,                                     # KL to the reference (starting) model
    loss_type="dapo",
    mask_truncated_completions=False,              # stop-string endings have no EOS and must stay in the loss
    reward_weights=reward_weights,
    bf16=True,
    gradient_checkpointing=True,
    logging_steps=5,
    save_strategy="steps",
    save_steps=args.save_steps,
    save_total_limit=args.save_total_limit,
    report_to="tensorboard",
    log_completions=False,
    model_init_kwargs={"dtype": "bfloat16"},
    seed=args.seed,
    data_seed=args.seed,
    **vllm_kwargs,
)
trainer = GRPOTrainer(model=model_path, reward_funcs=reward_funcs, args=config, train_dataset=train)

if args.use_vllm:
    # TRL pads token ids and sampling log-probabilities separately, so a length mismatch (possible if a stop
    # string trimmed one list and not the other) would corrupt the loss silently. Stop instead.
    _generate = trainer.vllm_generation.generate

    def checked_generate(*a, **kw):
        out = _generate(*a, **kw)
        ids, logps = out[1], out[2]
        if logps is not None:
            bad = sum(len(i) != len(l) for i, l in zip(ids, logps))
            if bad:
                raise RuntimeError(f"{bad} of {len(ids)} completions have token and log-probability lists of "
                                   "different lengths")
        return out

    trainer.vllm_generation.generate = checked_generate
train_and_record(trainer, args.output, {
    "method": "grpo", "track": args.track, "model": model_path, "reward": args.reward, "seed": args.seed,
    "lr": args.lr, "beta": beta, "prompts_per_update": prompts_per_update, "max_completion_length": max_len,
    "epochs": epochs, "use_vllm": args.use_vllm, "group_stats": group_stats})
(Path(args.output) / "group_stats.json").write_text(json.dumps(group_stats, indent=2))
