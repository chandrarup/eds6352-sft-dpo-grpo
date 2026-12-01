"""Shared prompt format, answer extraction and dataset loading for SFT / DPO / GRPO."""
import re
from pathlib import Path

from datasets import load_from_disk

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
BASE_MODEL = str(ROOT / "models" / "Qwen2.5-1.5B-Instruct")

SYSTEM_PROMPT = (
    "You are a helpful math assistant. Solve the problem step by step. "
    "At the end, write the final numeric answer on its own line in the form '#### <number>'."
)


def make_prompt(question: str) -> list[dict]:
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": question.strip()},
    ]


# ---------------------------------------------------------------- base-model track (plain text, no chat template)
BASE_PT_MODEL = str(ROOT / "models" / "Qwen2.5-1.5B")
PLAIN_TEMPLATE = (
    "Question: {q}\nSolve the problem step by step. At the end, write the final numeric answer "
    "on its own line in the form '#### <number>'.\nAnswer: Let's think step by step.\n"
)
STOP_STRINGS = ["\nQuestion:", "\n\n\n", "<|endoftext|>", "<|im_end|>", "<|im_start|>"]
_FINAL_LINE = re.compile(r"####|final answer|the answer is|answer:", re.I)


def make_plain_prompt(question: str) -> str:
    return PLAIN_TEMPLATE.format(q=question.strip())


def truncate_completion(text: str) -> str:
    """Cut a plain-template completion where the solution ends: at the first stop string, then after the
    first line that states the final answer (base models often keep generating unrelated text)."""
    for s in STOP_STRINGS:
        text = text.split(s)[0]
    lines = text.split("\n")
    for i, line in enumerate(lines):
        m = _FINAL_LINE.search(line)  # the number must follow the keyword ("Step 5: Write the final answer" is not one)
        if m and re.search(_NUM, line[m.end():]):
            return "\n".join(lines[: i + 1])
    return text


def score_completion(text: str, gold, plain: bool) -> bool:
    """The one scoring rule shared by evaluation, GRPO rewards and DPO pair labels."""
    return is_correct(extract_answer(truncate_completion(text) if plain else text), gold)


def _to_number(s: str):
    s = s.replace(",", "").replace("$", "").strip().rstrip(".")
    try:
        v = float(s)
    except ValueError:
        return None
    return v


_NUM = r"-?\d[\d,]*(?:\.\d+)?|-?\.\d+"


def extract_answer(text: str):
    """Extract the model's final answer: prefer '#### x', then \\boxed{x}, then the last number."""
    m = re.findall(r"####\s*\$?\s*(" + _NUM + ")", text)
    if m:
        return _to_number(m[-1])
    m = re.findall(r"\\boxed\{\s*\$?(" + _NUM + r")\s*\}", text)
    if m:
        return _to_number(m[-1])
    m = re.findall(_NUM, text)
    return _to_number(m[-1]) if m else None


def extract_answer_v2(text: str):
    """Corrected reader, used for re-scoring only (training rewards and pair labels used extract_answer).
    Same as extract_answer, except when there is no '####' or \\boxed answer: if a line states the answer
    with a keyword ("Final answer: James delivers 1000 bags in 5 days."), take the FIRST number after the
    keyword on that line instead of the last number in the text. Rule chosen on GSM8K validation only."""
    if re.search(r"####\s*\$?\s*(?:" + _NUM + ")", text) or re.search(r"\\boxed\{\s*\$?(?:" + _NUM + r")\s*\}", text):
        return extract_answer(text)
    for line in text.split("\n"):
        m = re.search(r"final answer|the answer is|answer:", line, re.I)
        if m:
            nums = re.findall(_NUM, line[m.end():])
            if nums:
                return _to_number(nums[0])
    return extract_answer(text)


def is_correct(pred, gold, tol: float = 1e-4) -> bool:
    return pred is not None and gold is not None and abs(pred - gold) <= tol * max(1.0, abs(gold))


def clean_gsm8k_solution(answer: str) -> str:
    """Strip GSM8K calculator annotations like <<48/2=24>> and normalise the final line."""
    text = re.sub(r"<<[^>]*>>", "", answer).strip()
    body, _, final = text.rpartition("####")
    return f"{body.strip()}\n#### {final.strip()}"


def gsm8k_gold(answer: str) -> float:
    return _to_number(answer.split("####")[-1])


# ---------------------------------------------------------------- datasets
SPLIT_SEED = 1234  # fixed GSM8K train/validation split (90% / 10%)


def load_gsm8k(split: str):
    """split: 'train' (90% of the official train split), 'validation' (held-out 10%) or 'test'."""
    raw = load_from_disk(str(DATA / "gsm8k"))
    if split == "test":
        ds = raw["test"]
    else:
        parts = raw["train"].train_test_split(test_size=0.1, seed=SPLIT_SEED)
        ds = parts["train"] if split == "train" else parts["test"]
    return ds.map(lambda x: {"gold": gsm8k_gold(x["answer"])})


def load_eval_set(name: str):
    """Return a list of dicts {id, question, gold, reference} for gsm8k / gsm8k_val / svamp / asdiv."""
    if name in ("gsm8k", "gsm8k_val"):
        ds = load_gsm8k("test" if name == "gsm8k" else "validation")
        return [{"id": f"{name}-{i}", "question": r["question"], "gold": r["gold"], "reference": r["answer"]}
                for i, r in enumerate(ds)]
    if name == "svamp":
        ds = load_from_disk(str(DATA / "svamp"))["test"]
        return [
            {"id": f"svamp-{i}", "question": f"{r['Body'].strip()} {r['Question'].strip()}",
             "gold": float(r["Answer"]), "reference": f"Equation: {r['Equation'].strip()}\n#### {r['Answer']}"}
            for i, r in enumerate(ds)
        ]
    if name == "asdiv":
        ds = load_from_disk(str(DATA / "asdiv"))["validation"]
        out = []
        for i, r in enumerate(ds):
            # answers look like "9 (apples)"; skip non-numeric ones (e.g. ratios "2:3")
            gold = _to_number(r["answer"].split("(")[0].split(";")[0])
            if gold is not None:
                out.append({"id": f"asdiv-{i}", "question": f"{r['body'].strip()} {r['question'].strip()}",
                            "gold": gold, "reference": f"Formula: {r['formula'].strip()}\n#### {r['answer']}"})
        return out
    raise ValueError(name)
