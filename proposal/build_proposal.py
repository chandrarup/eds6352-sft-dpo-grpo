"""Build the one-page revised proposal (EDS 6352, 11 pt) as .docx."""
import sys
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Inches, Pt

OUT = Path(__file__).with_name("EDS_6352_Project_Proposal_Revised.docx")
MARGIN = float(sys.argv[1]) if len(sys.argv) > 1 else 0.6

doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Inches(8.5), Inches(11)
for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
    setattr(sec, side, Inches(MARGIN))

style = doc.styles["Normal"]
style.font.name = "Calibri"
style.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
style.font.size = Pt(11)
style.paragraph_format.space_after = Pt(2)
style.paragraph_format.space_before = Pt(0)
style.paragraph_format.line_spacing = 1.0


def para(parts, align=None, indent=None):
    """parts: list of (text, bold) or plain strings."""
    p = doc.add_paragraph()
    if align:
        p.alignment = align
    if indent is not None:
        p.paragraph_format.left_indent = Inches(indent)
        p.paragraph_format.first_line_indent = Inches(-0.18)
    for part in parts:
        text, bold = (part, False) if isinstance(part, str) else part
        r = p.add_run(text)
        r.bold = bold
    return p


para([("EDS 6352 - Natural Language Processing | Fall 2026 | Team 11 | Revised proposal", True)],
     align=WD_ALIGN_PARAGRAPH.CENTER)
para([("Title: ", True), "Comparing SFT, DPO, and GRPO for Mathematical Reasoning: Answer Accuracy and Reasoning Quality"])
para([("Team members: ", True), "Chandra Rup Daka; Ashrith Vadde; Sai Shreya Reddy Pasam."])

para([("Project Description: ", True),
      "We compare three ways of fine-tuning a small language model, Qwen2.5-1.5B-Instruct, to solve math word problems: "
      "supervised fine-tuning (SFT), direct preference optimization (DPO) and group relative policy optimization (GRPO). "
      "All three start from the same model and train on the same questions. Our baseline is ",
      ("Qwen2.5-1.5B-Instruct with no fine-tuning", True),
      ", run through the same prompt, test questions and evaluation as the three fine-tuned models. "
      "GRPO is rewarded only for the final number and our DPO pairs are labeled only by the final number, so a model "
      "could raise its score without reasoning better. We therefore measure both whether the final answer is right and "
      "whether the reasoning that produces it is valid."])

para([("Data sources: ", True),
      "Every question comes with its correct final answer; GSM8K also gives a step-by-step reference solution with each "
      "calculation marked inline (e.g. <<48/2=24>>). Training: GSM8K train split (7,473 questions); we keep a small part "
      "aside as a validation set for tuning. Testing: GSM8K test (1,319 questions), SVAMP (300) and ASDiv (2,174 with "
      "numeric answers); SVAMP and ASDiv are never used for training. Papers: Cobbe et al., 2021 (GSM8K); "
      "Patel et al., 2021 (SVAMP); Miao et al., 2020 (ASDiv)."])
para(["GSM8K: https://huggingface.co/datasets/openai/gsm8k | SVAMP: https://huggingface.co/datasets/ChilleD/SVAMP | "
      "ASDiv: https://huggingface.co/datasets/EleutherAI/asdiv"])

para([("Approaches and individual contributions: ", True),
      "Each of us fine-tunes a separate copy of the base model with Hugging Face TRL and builds one part of the "
      "reasoning evaluation."])
para(["1. ", ("Sai Shreya Reddy Pasam (SFT): ", True),
      "Fine-tune on the GSM8K step-by-step solutions (SFTTrainer), choosing learning rate and epochs on the validation "
      "set. Builds the arithmetic step checker: a script that extracts every intermediate calculation from model outputs "
      "(e.g. “3 × 60 = 180”, LaTeX, money, percentages) and recomputes it, first validated on the GSM8K "
      "reference solutions, whose marked steps are known to be correct."], indent=0.18)
para(["2. ", ("Ashrith Vadde (DPO): ", True),
      "The base model answers each training question eight times; a correct answer is paired with an incorrect one and "
      "the model is trained to prefer the correct one (DPOTrainer). Builds the blinded hand-grading web page and "
      "computes grader agreement."], indent=0.18)
para(["3. ", ("Chandra Rup Daka (GRPO): ", True),
      "The model writes eight answers per question; correct final numbers get a reward of 1 and wrong ones 0 "
      "(GRPOTrainer). We also track how many questions are always right or always wrong. Builds the LLM-judge pipeline "
      "through the Claude API."], indent=0.18)
para(["All three of us share data preparation, hand grading and the final report. Every system uses the same prompt, "
      "test questions and answer-checking script, so the results are directly comparable."])

para([("Evaluation metrics: ", True),
      "Every metric is reported for the baseline and the three fine-tuned models."])
para(["1. ", ("Final-answer accuracy: ", True),
      "% of test questions whose final number matches the gold answer, plus format adherence, response length, training "
      "time and GPU memory. Each method is trained with three random seeds (mean and spread). McNemar’s test "
      "compares each model with the baseline on the same questions. We read a sample of wrong answers to catch "
      "answer-extraction failures."], indent=0.18)
para(["2. ", ("Human grading of reasoning: ", True),
      "For each system (one seed per method) we sample 100 GSM8K test answers with a correct final number and 25 with a "
      "wrong one, shuffled with the system name hidden. Two of us grade each answer as Valid, Minor issue or Flawed and "
      "note the first faulty step and error type; the third member resolves disagreements. We report each system’s "
      "rate of right answers with flawed reasoning (with 95% confidence intervals) and grader agreement (percent "
      "agreement and Cohen’s κ, target ≥ 0.6)."], indent=0.18)
para(["3. ", ("Arithmetic step accuracy: ", True),
      "% of extracted calculations that are computed correctly, and % of correct-answer solutions containing at least "
      "one arithmetic error, on all three test sets."], indent=0.18)
para(["4. ", ("LLM judge: ", True),
      "Claude Opus 5.5 (claude-opus-5-5, Anthropic API; Google Gemini through its API as fallback) grades every "
      "solution step by step on all three test sets with the same rubric. It is trusted only if its Cohen’s κ "
      "with our consensus hand grades is ≥ 0.6 on 400 graded items not used to write its prompt. We then report its "
      "valid-reasoning rate and “correct and valid” accuracy: answers that are right for the right reason."],
     indent=0.18)

para([("Computational Resources: ", True),
      "One NVIDIA RTX PRO 6000 Blackwell Max-Q GPU (96 GB) on a lab server with PyTorch, Hugging Face Transformers and "
      "TRL; the Anthropic API (Message Batches) for the LLM judge."])

doc.save(OUT)
print(OUT)
