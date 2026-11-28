"""Training sets built from the base model's own sampled answers (no new sampling).

Source: data/study_dpo_base/dpo_samples.jsonl - 8 answers per GSM8K training question, sampled from the untuned
base model at temperature 1.0 and labelled right or wrong by the final number. This is the same budget GRPO
sees in one epoch (8 answers for each of the 6,725 training questions).

python -m src.build_selfgen_data     ->  data/study_selfgen/
  sft_correct.jsonl    every distinct correct answer as a prompt/completion row (rejection-sampling fine-tuning,
                       Yuan et al. 2023, arXiv:2308.01825)
  dpo_pairs_all.jsonl  (chosen = correct, rejected = wrong) pairs that use every distinct sampled answer at least
                       once: for a question with g correct and b wrong answers, max(g, b) pairs, cycling through
                       the shorter list. The original Part B DPO set used at most 2 pairs per question.
"""
import json
import random

from src.common import DATA, make_plain_prompt

random.seed(0)
out = DATA / "study_selfgen"
out.mkdir(parents=True, exist_ok=True)
stats = {"questions": 0, "questions_with_correct": 0, "sft_rows": 0, "mixed_questions": 0, "dpo_pairs": 0}
with open(DATA / "study_dpo_base" / "dpo_samples.jsonl", encoding="utf-8") as src, \
        open(out / "sft_correct.jsonl", "w", encoding="utf-8") as fs, \
        open(out / "dpo_pairs_all.jsonl", "w", encoding="utf-8") as fp:
    for line in src:
        r = json.loads(line)
        prompt = make_plain_prompt(r["question"])
        good = sorted({c for c, ok in zip(r["completions"], r["correct"]) if ok and c})
        bad = sorted({c for c, ok in zip(r["completions"], r["correct"]) if not ok and c})
        stats["questions"] += 1
        stats["questions_with_correct"] += bool(good)
        for c in good:
            fs.write(json.dumps({"prompt": prompt, "completion": c}) + "\n")
            stats["sft_rows"] += 1
        if good and bad:
            stats["mixed_questions"] += 1
            random.shuffle(good)
            random.shuffle(bad)
            for i in range(max(len(good), len(bad))):
                fp.write(json.dumps({"prompt": prompt, "chosen": good[i % len(good)],
                                     "rejected": bad[i % len(bad)]}) + "\n")
                stats["dpo_pairs"] += 1
(out / "stats.json").write_text(json.dumps(stats, indent=2))
print(json.dumps(stats, indent=2))
