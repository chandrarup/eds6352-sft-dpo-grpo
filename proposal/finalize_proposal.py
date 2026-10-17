"""Rewrite the team's revised proposal text in a copy, keeping its formatting and hyperlinks.

usage: python finalize_proposal.py <input.docx> <output.docx> [margin_inches]
"""
import sys

import docx
from docx.shared import Inches

src, dst = sys.argv[1], sys.argv[2]
margin = float(sys.argv[3]) if len(sys.argv) > 3 else None

# paragraph index -> (bold label or None for the title, body text); index 5 (dataset hyperlinks) is left untouched
TEXT = {
    1: (None, "Comparing SFT, DPO, and GRPO for Mathematical Reasoning"),
    3: ("Project description: ",
        "We fine-tune Qwen2.5-1.5B-Instruct for math word problems with supervised fine-tuning (SFT), direct "
        "preference optimization (DPO), and group relative policy optimization (GRPO). DPO labels and GRPO rewards "
        "check only the final answer, so we measure both answer accuracy and whether the written reasoning is valid."),
    4: ("Data sources: ",
        "GSM8K (Cobbe et al., 2021) has 7,473 training questions with worked solutions, of which a fixed 10% is held "
        "out for validation, and 1,319 test questions. We also test on SVAMP (Patel et al., 2021; 300 questions) and "
        "the numeric-answer subset of ASDiv (Miao et al., 2020), which are never used for training or tuning. All "
        "test questions have gold final answers."),
    6: ("Approaches and individual contributions: ",
        "Each of us trains one model with Hugging Face TRL and builds one evaluation component."),
    7: ("1. Sai Shreya Reddy Pasam (SFT): ",
        "Trains on the reference solutions with SFTTrainer, tuning learning rate and epochs on the validation set. "
        "Builds the arithmetic checker and tests it on marked reference calculations and deliberately wrong examples."),
    8: ("2. Ashrith Vadde (DPO): ",
        "Samples eight base-model responses per question and pairs a correct with an incorrect final answer for "
        "DPOTrainer, reporting how many questions yield a pair. Builds the blinded grading sheet and agreement "
        "calculations."),
    9: ("3. Chandra Rup Daka (GRPO): ",
        "Trains with GRPOTrainer on eight responses per question (reward 1 for a correct final number, 0 otherwise) "
        "and tracks groups that are all correct or all wrong. Builds the LLM-judge API pipeline."),
    10: ("Baseline and shared controls: ",
         "Qwen2.5-1.5B-Instruct with no additional fine-tuning. All four systems share the test questions, prompt, "
         "decoding settings, answer parser, and reasoning evaluation, and training uses one fixed GSM8K split. We "
         "all share data preparation, grading, and reporting."),
    11: ("Evaluation: ", "The baseline and the three trained models all receive these evaluations."),
    12: ("1. Final answers and efficiency: ",
         "Numeric-answer accuracy, format compliance, response length, training time, and peak GPU memory. Each "
         "method is trained with three seeds (mean and standard deviation), and paired McNemar tests compare each "
         "trained model with the baseline within each seed. We also inspect extraction failures."),
    13: ("2. Human reasoning audit: ",
         "For each system we sample 75 correct-answer and 25 incorrect-answer responses across the three test sets "
         "(400 total), using one seed per method chosen in advance. Two of us independently grade each anonymized "
         "response: 0 = invalid or missing, 1 = partly correct with arithmetic or logical errors, 2 = fully valid "
         "(valid alternative methods accepted). Only a 2 counts as valid, and graders record the first "
         "error. We report percent agreement and weighted Cohen's kappa before the third teammate settles "
         "disagreements, then the rate of flawed reasoning among correct answers with 95% confidence intervals."),
    14: ("3. Arithmetic verification: ",
         "A script extracts calculations that are written out explicitly in supported forms (<<48/2=24>> markers and "
         "ordinary equations) and recomputes them with a restricted parser. To measure missed steps, we "
         "compare its output with calculations we identify by hand in a sample of model responses. We report correct "
         "calculations among parseable ones, coverage against the hand-identified steps, and correct-answer responses "
         "with an arithmetic error. Unparseable steps are counted separately, never as passes. Correct arithmetic "
         "alone does not show valid logic."),
    15: ("4. LLM reasoning judge: ",
         "Claude Haiku 5.5 (claude-haiku-5-5, Anthropic API) grades every test solution from every system and seed, "
         "blind to the system, and returns step judgments, the first error, and the same 0-2 score. We tune its prompt on about 40 hand-graded responses "
         "to GSM8K validation questions, freeze it, and compare it with the 400 adjudicated human grades (percent "
         "agreement, confusion matrix, weighted kappa; target at least 0.6). If it falls short, we switch to Claude "
         "Sonnet 5.5 and validate it on a new held-out human-graded sample, since the original 400 "
         "were used to choose it. We report the valid-reasoning rate, accuracy requiring valid reasoning, and "
         "flawed reasoning among correct answers."),
    16: ("Computational resources: ",
         "One NVIDIA RTX PRO 6000 Blackwell Max-Q GPU (96 GB) with PyTorch, Transformers, and TRL; Anthropic Message "
         "Batches for the judge, with judgments logged and costs piloted first."),
}

d = docx.Document(src)
paras = d.paragraphs
assert len(paras) == 17, len(paras)
for i, (label, body) in TEXT.items():
    runs = paras[i].runs
    if label is None:  # single bold run (title)
        runs[0].text = body
        for r in runs[1:]:
            r._r.getparent().remove(r._r)
        continue
    assert runs[0].bold and len(runs) == 2, (i, [(r.bold, r.text) for r in runs])
    runs[0].text, runs[1].text = label, body

if margin:
    for s in d.sections:
        s.left_margin = s.right_margin = s.top_margin = s.bottom_margin = Inches(margin)
d.save(dst)
print("saved", dst, "words:", sum(len(p.text.split()) for p in d.paragraphs))
