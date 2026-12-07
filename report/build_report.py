"""Build the Team 11 final report (EDS 6352) as .docx: single column, single spacing, 11 pt body, IEEE citations.

Every number comes from docs/experiment_log.md (corrected answer reader, entries 37 to 54).
Citations are written as [@key]; they are numbered in order of first use and listed in REFS.
"""
import re
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

HERE = Path(__file__).parent
FIG = HERE / "figures"
OUT = HERE / "Team11_Final_Report.docx"
NAVY = RGBColor(0x14, 0x21, 0x3D)

REFS = {
    "cobbe": 'K. Cobbe, V. Kosaraju, M. Bavarian, M. Chen, H. Jun, L. Kaiser, M. Plappert, J. Tworek, J. Hilton, R. Nakano, C. Hesse, and J. Schulman, "Training verifiers to solve math word problems," arXiv:2110.14168, 2021.',
    "wei": 'J. Wei, X. Wang, D. Schuurmans, M. Bosma, B. Ichter, F. Xia, E. Chi, Q. V. Le, and D. Zhou, "Chain-of-thought prompting elicits reasoning in large language models," in Proc. Adv. Neural Inf. Process. Syst. (NeurIPS), vol. 35, 2022, pp. 24824-24837.',
    "ouyang": 'L. Ouyang et al., "Training language models to follow instructions with human feedback," in Proc. Adv. Neural Inf. Process. Syst. (NeurIPS), vol. 35, 2022, pp. 27730-27744.',
    "schulman": 'J. Schulman, F. Wolski, P. Dhariwal, A. Radford, and O. Klimov, "Proximal policy optimization algorithms," arXiv:1707.06347, 2017.',
    "rafailov": 'R. Rafailov, A. Sharma, E. Mitchell, S. Ermon, C. D. Manning, and C. Finn, "Direct preference optimization: Your language model is secretly a reward model," in Proc. Adv. Neural Inf. Process. Syst. (NeurIPS), vol. 36, 2023.',
    "shao": 'Z. Shao et al., "DeepSeekMath: Pushing the limits of mathematical reasoning in open language models," arXiv:2402.03300, 2024.',
    "r1": 'DeepSeek-AI, "DeepSeek-R1: Incentivizing reasoning capability in LLMs via reinforcement learning," arXiv:2501.12948, 2025.',
    "lambert": 'N. Lambert et al., "Tulu 3: Pushing frontiers in open language model post-training," arXiv:2411.15124, 2024.',
    "qwen": 'Qwen Team, A. Yang et al., "Qwen2.5 technical report," arXiv:2412.15115, 2024.',
    "zeng": 'W. Zeng, Y. Huang, Q. Liu, W. Liu, K. He, Z. Ma, and J. He, "SimpleRL-Zoo: Investigating and taming zero reinforcement learning for open base models in the wild," arXiv:2503.18892, 2025.',
    "yuan": 'Z. Yuan, H. Yuan, C. Li, G. Dong, K. Lu, C. Tan, C. Zhou, and J. Zhou, "Scaling relationship on learning mathematical reasoning with large language models," arXiv:2308.01825, 2023.',
    "pang": 'R. Y. Pang, W. Yuan, K. Cho, H. He, S. Sukhbaatar, and J. Weston, "Iterative reasoning preference optimization," in Proc. Adv. Neural Inf. Process. Syst. (NeurIPS), vol. 37, 2024.',
    "dapo": 'Q. Yu et al., "DAPO: An open-source LLM reinforcement learning system at scale," arXiv:2503.14476, 2025.',
    "lightman": 'H. Lightman et al., "Let\'s verify step by step," arXiv:2305.20050, 2023.',
    "zheng": 'L. Zheng et al., "Judging LLM-as-a-judge with MT-Bench and Chatbot Arena," in Proc. Adv. Neural Inf. Process. Syst. (NeurIPS), vol. 36, 2023.',
    "gsm1k": 'H. Zhang et al., "A careful examination of large language model performance on grade school arithmetic," arXiv:2405.00332, 2024.',
    "patel": 'A. Patel, S. Bhattamishra, and N. Goyal, "Are NLP models really able to solve simple math word problems?," in Proc. Conf. North Amer. Chapter Assoc. Comput. Linguistics (NAACL-HLT), 2021, pp. 2080-2094.',
    "miao": 'S.-Y. Miao, C.-C. Liang, and K.-Y. Su, "A diverse corpus for evaluating and developing English math word problem solvers," in Proc. 58th Annu. Meeting Assoc. Comput. Linguistics (ACL), 2020, pp. 975-984.',
    "hf_gsm8k": 'OpenAI, "GSM8K (main configuration)," Hugging Face Datasets. [Online]. Available: https://huggingface.co/datasets/openai/gsm8k. Accessed: Dec. 3, 2026.',
    "hf_svamp": 'ChilleD, "SVAMP," Hugging Face Datasets. [Online]. Available: https://huggingface.co/datasets/ChilleD/SVAMP. Accessed: Dec. 3, 2026.',
    "hf_asdiv": 'EleutherAI, "ASDiv," Hugging Face Datasets. [Online]. Available: https://huggingface.co/datasets/EleutherAI/asdiv. Accessed: Dec. 3, 2026.',
    "hf_qwen": 'Qwen Team, "Qwen2.5-1.5B," Hugging Face model card. [Online]. Available: https://huggingface.co/Qwen/Qwen2.5-1.5B. Accessed: Dec. 3, 2026.',
    "vaswani": 'A. Vaswani et al., "Attention is all you need," in Proc. Adv. Neural Inf. Process. Syst. (NeurIPS), vol. 30, 2017.',
    "ainslie": 'J. Ainslie, J. Lee-Thorp, M. de Jong, Y. Zemlyanskiy, F. Lebron, and S. Sanghai, "GQA: Training generalized multi-query transformer models from multi-head checkpoints," in Proc. Conf. Empirical Methods Natural Lang. Process. (EMNLP), 2023, pp. 4895-4901.',
    "su": 'J. Su, M. Ahmed, Y. Lu, S. Pan, W. Bo, and Y. Liu, "RoFormer: Enhanced transformer with rotary position embedding," Neurocomputing, vol. 568, 2024, Art. no. 127063.',
    "shazeer": 'N. Shazeer, "GLU variants improve transformer," arXiv:2002.05202, 2020.',
    "paszke": 'A. Paszke et al., "PyTorch: An imperative style, high-performance deep learning library," in Proc. Adv. Neural Inf. Process. Syst. (NeurIPS), vol. 32, 2019.',
    "wolf": 'T. Wolf et al., "Transformers: State-of-the-art natural language processing," in Proc. Conf. Empirical Methods Natural Lang. Process.: Syst. Demonstrations (EMNLP), 2020, pp. 38-45.',
    "trl": 'L. von Werra et al., "TRL: Transformer reinforcement learning," GitHub repository, version 1.14.2. [Online]. Available: https://github.com/huggingface/trl. Accessed: Dec. 3, 2026.',
    "kwon": 'W. Kwon et al., "Efficient memory management for large language model serving with PagedAttention," in Proc. 29th ACM Symp. Operating Syst. Principles (SOSP), 2023, pp. 611-626.',
    "modal": 'Modal Labs, "Modal documentation," [Online]. Available: https://modal.com/docs. Accessed: Dec. 3, 2026.',
    "anthropic": 'Anthropic, "Claude Haiku 5.5 overview," Claude Platform documentation, model claude-haiku-5-5, released Oct. 7, 2026. [Online]. Available: https://platform.claude.com/docs/en/models/haiku-5-5/overview. Accessed: Dec. 3, 2026.',
    "mcnemar": 'Q. McNemar, "Note on the sampling error of the difference between correlated proportions or percentages," Psychometrika, vol. 12, no. 2, pp. 153-157, 1947.',
    "cohen": 'J. Cohen, "A coefficient of agreement for nominal scales," Educ. Psychol. Meas., vol. 20, no. 1, pp. 37-46, 1960.',
    "landis": 'J. R. Landis and G. G. Koch, "The measurement of observer agreement for categorical data," Biometrics, vol. 33, no. 1, pp. 159-174, 1977.',
}
order: list[str] = []


def cite(text: str) -> str:
    def repl(m):
        nums = []
        for k in m.group(1).split(";"):
            k = k.strip().lstrip("@")
            if k not in REFS:
                raise KeyError(k)
            if k not in order:
                order.append(k)
            nums.append(order.index(k) + 1)
        return "[" + "], [".join(map(str, nums)) + "]"
    return re.sub(r"\[(@[^\]]+)\]", repl, text)


doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Inches(8.5), Inches(11)
for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
    setattr(sec, side, Inches(0.9))
normal = doc.styles["Normal"]
normal.font.name = "Calibri"
normal.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
normal.font.size = Pt(11)
pf = normal.paragraph_format
pf.space_after, pf.space_before, pf.line_spacing = Pt(4), Pt(0), 1.0

# page numbers in the footer
fp = sec.footer.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
for kind, txt in (("begin", None), (None, "PAGE"), ("end", None)):
    r = fp.add_run()
    if kind:
        el = OxmlElement("w:fldChar"); el.set(qn("w:fldCharType"), kind); r._r.append(el)
    else:
        el = OxmlElement("w:instrText"); el.set(qn("xml:space"), "preserve"); el.text = txt; r._r.append(el)
    r.font.size = Pt(9)


def runs(p, text, size=None, italic=False):
    """Add text with **bold** and *italic* spans."""
    for part in re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*)", cite(text)):
        if not part:
            continue
        if part.startswith("**"):
            r = p.add_run(part[2:-2]); r.bold = True
        elif part.startswith("*"):
            r = p.add_run(part[1:-1]); r.italic = True
        else:
            r = p.add_run(part); r.italic = italic
        if size:
            r.font.size = Pt(size)
    return p


def P(text, align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=None, after=None):
    p = doc.add_paragraph(); p.alignment = align
    if after is not None:
        p.paragraph_format.space_after = Pt(after)
    return runs(p, text, size)


def H1(text):
    p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(8); p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text); r.bold = True; r.font.size = Pt(13); r.font.color.rgb = NAVY


def H2(text):
    p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(4); p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text); r.bold = True; r.font.size = Pt(11.5); r.font.color.rgb = NAVY


def EQ(text, label):
    t = doc.add_table(rows=1, cols=2)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    a, b = t.rows[0].cells
    a.width, b.width = Inches(5.9), Inches(0.6)
    pa = a.paragraphs[0]; pa.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = pa.add_run(text); r.font.name = "Cambria Math"; r.font.size = Pt(10.5)
    pb = b.paragraphs[0]; pb.alignment = WD_ALIGN_PARAGRAPH.RIGHT; pb.add_run(f"({label})")


def shade(cell, hex_fill):
    tcPr = cell._tc.get_or_add_tcPr()
    sh = OxmlElement("w:shd"); sh.set(qn("w:val"), "clear"); sh.set(qn("w:color"), "auto"); sh.set(qn("w:fill"), hex_fill)
    tcPr.append(sh)


def CAP(text):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(6)
    runs(p, text, size=9.5)


def TABLE(caption, rows, widths, bold_rows=(), hi_cells=(), size=9.5):
    cp = doc.add_paragraph(); cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cp.paragraph_format.keep_with_next = True; cp.paragraph_format.space_before = Pt(4)
    cp.paragraph_format.space_after = Pt(2)
    runs(cp, caption, size=9.5)
    t = doc.add_table(rows=len(rows), cols=len(rows[0]))
    t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            c = t.cell(i, j); c.width = Inches(widths[j])
            p = c.paragraphs[0]; p.paragraph_format.space_after = Pt(0)
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if j == 0 else WD_ALIGN_PARAGRAPH.CENTER
            runs(p, str(val), size=size)
            if i == 0:
                shade(c, "DCE2EC")
                for r in p.runs:
                    r.bold = True
            if i in bold_rows:
                for r in p.runs:
                    r.bold = True
            if (i, j) in hi_cells:
                shade(c, "E4DAF7")
    doc.add_paragraph().paragraph_format.space_after = Pt(0)


def FIGURE(name, width, caption):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True; p.paragraph_format.space_after = Pt(0)
    p.add_run().add_picture(str(FIG / name), width=Inches(width))
    CAP(caption)


def BULLETS(items):
    for it in items:
        p = doc.add_paragraph(style="List Bullet"); p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.space_after = Pt(2)
        runs(p, it)


# ---------------------------------------------------------------- title block
t = doc.add_paragraph(); t.alignment = WD_ALIGN_PARAGRAPH.CENTER; t.paragraph_format.space_after = Pt(2)
r = t.add_run("Comparing SFT, DPO, and GRPO for Mathematical Reasoning"); r.bold = True; r.font.size = Pt(17)
r.font.color.rgb = NAVY
P("Team 11: Chandra Rup Daka (team lead), Ashrith Vadde, Sai Shreya Reddy Pasam", WD_ALIGN_PARAGRAPH.CENTER, after=0)
P("EDS 6352 Natural Language Processing, University of Houston. Final project report, December 2026.",
  WD_ALIGN_PARAGRAPH.CENTER, size=10, after=8)

H2("Abstract")
P("We trained one small language model, Qwen2.5-1.5B (base), with three post-training methods and compared them on grade-school math word problems. The methods are supervised fine-tuning (SFT), direct preference optimization (DPO) and group relative policy optimization (GRPO). All three use the same 6,725 GSM8K training questions. We test on 3,793 questions that the models never trained on: GSM8K test, SVAMP and ASDiv. Our main metric is the exact-match solve rate: the share of questions where the final number equals the gold answer. GRPO raised the solve rate from 75.3% to 84.0% (mean of three runs), and the gain is significant on GSM8K and ASDiv in every run. SFT on the reference solutions lowered it to 72.1%, and DPO raised it to 76.7%. A control run with a random score reached only 76.9%, so most of the GRPO gain comes from the right-or-wrong signal. Three checks of the reasoning (an arithmetic script, an LLM judge and 300 answers graded by hand) show that GRPO's extra right answers come with valid reasoning. Where an experiment could test the cause of a result, we ran it. Where no such test was possible, we call the cause a hypothesis.")

# ---------------------------------------------------------------- 1 introduction
H1("1. Introduction")
H2("1.1 Problem statement")
P("A math word problem gives a short story with numbers and asks for one number. An example from GSM8K [@cobbe] is: \"Mazie gives 52 marbles to twins Dallas and Darla. Dallas has 21 left after he dropped 4. How many did Darla get?\" To answer, the model must read the story, choose the right operations, compute each step and stop at the answer (21 + 4 = 25, then 52 - 25 = 27). The base model that we start from wrote \"4\" for this question. After GRPO training, the same model wrote three numbered steps and the answer 27.")
P("Our question is: **which post-training method best improves a small model on such problems, why, and at what cost?** We compare SFT, DPO and GRPO under the same model, the same training questions and the same test procedure. We also check whether a higher solve rate comes with valid reasoning, because a model can reach the right number by a wrong path.")

H2("1.2 Background: how a language model solves a problem")
P("A language model reads text and gives a probability to each possible next word piece. To write an answer, it picks a word piece, adds it to the text and repeats. In *greedy decoding* it always picks the most probable piece; we use greedy decoding for every test score, so each model gives one fixed answer per question. In *sampling* it picks a piece at random in proportion to its probability (temperature 1.0); the same question then gives different answers. DPO and GRPO use sampling during training to get several attempts per question.")
P("A model learns in two stages. *Pretraining* teaches it to continue very large amounts of web text. The result is a *base model*: it can continue text, but it does not reliably follow a request or stop at the answer. *Post-training* then changes the model with a smaller, targeted signal. All three of our methods are post-training methods, and they differ only in the signal that they learn from:")
BULLETS([
    "**SFT** learns from a worked solution. It makes each word of the reference solution more probable, like a student who copies the worked answer at the back of the textbook.",
    "**DPO** learns from pairs. For each question it gets one right and one wrong answer of the model. It makes the right one more probable than the wrong one, like a teacher who pins a good and a bad attempt side by side.",
    "**GRPO** learns from scores of fresh attempts. The current model tries each question 8 times, and a rule marks each try right or wrong. The model then makes the tries that beat the group average more probable. The teacher only ticks or crosses, and the student tries again the next day with new attempts.",
])
P("For math, a rule can check the final number, so GRPO needs no reference solution and no trained reward model. This setup is called reinforcement learning with verifiable rewards (RLVR) [@lambert].")

H2("1.3 Literature review")
P("Cobbe et al. [@cobbe] released GSM8K and showed that small models fine-tuned on its solutions make many errors; they improved results with a separate verifier that ranks sampled solutions. Wei et al. [@wei] showed that a model solves more problems when it writes the intermediate steps (chain of thought). Post-training with human feedback first used a learned reward model and PPO [@ouyang; @schulman]. DPO [@rafailov] removes the reward model and the sampling loop: it trains directly on fixed preference pairs with a classification-style loss. GRPO [@shao] keeps the sampling loop but removes the value network of PPO. It uses the mean score of a group of answers to the same question as the baseline. DeepSeekMath [@shao] introduced GRPO with a trained reward model. DeepSeek-R1 [@r1] then used GRPO with rule-based rewards that check the final answer, and Tulu 3 [@lambert] named this approach RLVR.")
P("Several studies are close to our setup. Qwen2.5 [@qwen] post-trained the Instruct versions of our model family with SFT, then offline DPO, then online GRPO. SimpleRL-Zoo [@zeng] applied GRPO with a right-or-wrong reward directly to base models, including Qwen2.5-1.5B, and reported GSM8K gains; we use it as a reference point. Yuan et al. [@yuan] showed that SFT on the model's own correct sampled answers (rejection-sampling fine-tuning) beats SFT on reference solutions. Pang et al. [@pang] found that DPO on reasoning pairs needs an extra likelihood term on the chosen answer. DAPO [@dapo] proposed changes to GRPO, including a loss that averages over all answer words; we use that loss form. Lightman et al. [@lightman] graded each reasoning step by hand. Zheng et al. [@zheng] studied when an LLM judge agrees with people. Zhang et al. [@gsm1k] found signs that some models had seen GSM8K questions in pretraining. We found the same for our base model (Section 4.2).")

H2("1.4 Change of starting model")
P("Our proposal named Qwen2.5-1.5B-Instruct. In a first study we trained that model with all three methods. Its GSM8K test solve rate moved by -4.5 to +2.8 points. The Qwen2.5 report [@qwen] states that the Instruct model was already post-trained with SFT, DPO and GRPO. Our explanation is that our methods repeated work that was already done; we did not run a control to separate this from our other setting changes. We therefore moved to the base model, which has had no post-training. This report presents the base-model study only.")

# ---------------------------------------------------------------- 2 data
H1("2. Datasets")
P("Table 1 lists the data. We train only on GSM8K train questions. We split the official GSM8K train set (7,473 questions) 90/10 with a fixed seed into 6,725 training and 748 validation questions. We use the validation questions only to choose settings; we never choose anything on a test set. SVAMP and ASDiv are never used for training, so they show whether a gain transfers to new question styles.")
TABLE("Table 1. Datasets. All are public; the links point to the copies that we downloaded.", [
    ["Dataset", "Content", "Our use", "Questions", "Source"],
    ["GSM8K [@cobbe]", "Grade-school problems, 2 to 8 steps, with a worked reference solution",
     "Train 6,725 / validation 748 / test 1,319", "8,792", "[@hf_gsm8k]"],
    ["SVAMP [@patel]", "One-step problems with changed wording and extra numbers", "Test only", "300", "[@hf_svamp]"],
    ["ASDiv [@miao]", "Diverse elementary problems; we keep those with one numeric answer", "Test only", "2,174",
     "[@hf_asdiv]"],
], [1.05, 2.45, 1.6, 0.75, 0.6])
P("We downloaded the three datasets and the model from Hugging Face: GSM8K (https://huggingface.co/datasets/openai/gsm8k), SVAMP (https://huggingface.co/datasets/ChilleD/SVAMP), ASDiv (https://huggingface.co/datasets/EleutherAI/asdiv) and Qwen2.5-1.5B (https://huggingface.co/Qwen/Qwen2.5-1.5B).")
P("We pool the three test sets into one figure, \"all 3,793\", weighted by set size. For example, the base model solves 64.8% of GSM8K test, 76.3% of SVAMP and 81.5% of ASDiv, which gives 75.3% over all 3,793 questions. A simple average of the three rates gives 74.2%, because it gives the 300 SVAMP questions the same weight as the 2,174 ASDiv questions.")

# ---------------------------------------------------------------- 3 method
H1("3. Methodology")
H2("3.1 Model")
P("All methods start from Qwen2.5-1.5B (base) [@qwen; @hf_qwen], a decoder-only transformer [@vaswani] (Fig. 1). It has 28 decoder blocks. Each block has self-attention with rotary positions [@su] and grouped key/value heads [@ainslie], and a SwiGLU feed-forward layer [@shazeer]. We train all 1,543,714,304 parameters (full fine-tuning, no adapters, nothing frozen) in bf16 with gradient checkpointing.")
FIGURE("fig1_model.png", 5.6, "Fig. 1. The model that every method trains: Qwen2.5-1.5B, with its main sizes.")

H2("3.2 Prompt, decoding and answer reading")
P("The base model does not know chat markers, so we use a plain prompt: \"Question: ... Answer: Let's think step by step.\" Answers stop at stop strings or at 1,024 new word pieces. No input is ever cut. For scoring, a fixed *answer reader* takes the final number. It first looks for the number after \"####\" or in a box. Next it looks for the first number after a phrase such as \"The answer is\". Else it takes the last number in the text. We added the keyword rule after the hand grading showed a problem: the first reader always took the last number, and sometimes that number came from a later summary sentence. We chose the fix on validation and re-scored every model with it. The GRPO rewards and the DPO pair labels came from the first reader, and we did not retrain. The model's own configuration file sets a repetition penalty of 1.1. A validation check showed that it lowered every model by a similar amount, because a word problem needs repeated numbers. We switched it off for all models.")

H2("3.3 The three training methods")
FIGURE("fig2_methods.png", 5.7, "Fig. 2. The three training methods. SFT and DPO learn from fixed data; GRPO makes new answers with the updated model at every update.")
P("**SFT.** For a question *x* and its reference solution *y*, SFT lowers the negative log-likelihood of the solution, one word piece at a time:")
EQ("L_SFT(θ) = − Σ_t log π_θ( y_t | x, y_<t )", 1)
P("Here π_θ is the model and y_<t is the solution up to position *t*. Only the solution words count in the loss, not the question words. The model sees the same 6,725 solutions in each epoch.")
P("**DPO.** We first let the base model answer each training question 8 times (53,800 answers, 48.2% right). 5,718 questions gave at least one right and one wrong answer. From these we made 10,014 pairs (up to 2 per question) of a chosen (right) answer y_w and a rejected (wrong) answer y_l. A frozen copy of the starting model, π_ref, is the reference. DPO [@rafailov] lowers")
EQ("L_DPO(θ) = − log σ( β [ log π_θ(y_w|x)/π_ref(y_w|x) − log π_θ(y_l|x)/π_ref(y_l|x) ] )", 2)
P("where σ is the logistic function and β = 0.1 limits how far the model moves from π_ref. In plain words: the model must raise the right answer more than the reference does, and lower the wrong answer more than the reference does. The pairs are made once, before training, and do not change.")
P("**GRPO.** At each update, GRPO [@shao] takes 32 training questions. The current model writes G = 8 answers o_1, ..., o_8 to each, by sampling. A rule gives each answer a reward r_i = 1 if its final number equals the gold answer, else 0. Each answer then gets an *advantage*, its score relative to its own group:")
EQ("A_i = ( r_i − mean(r_1..r_8) ) / std(r_1..r_8)", 3)
P("The model makes each word piece of an answer more probable in proportion to that answer's advantage, with a small penalty for moving away from the starting model π_ref. We use the loss form of DAPO [@dapo], which averages over all answer words of the batch:")
EQ("L_GRPO(θ) = − (1 / Σ_i |o_i|) Σ_i Σ_t A_i · log π_θ( o_i,t | q, o_i,<t ) + β · KL( π_θ ‖ π_ref ),  β = 10⁻⁴", 4)
P("Each batch of answers gets one gradient step, so the PPO-style ratio clip of GRPO has no effect in our runs. A worked example (Fig. 2, third row): for the zoo question \"21 penguins and twice as many polar bears; how many animals?\", 5 of 8 answers give 63 (right). The mean score is 5/8 = 0.63. A right answer gets 1 − 0.63 = +0.37 before the division by the spread, so it becomes more probable. A wrong answer gets 0 − 0.63 = −0.63, so it becomes less probable. If all 8 answers are right, or all are wrong, every advantage is zero and the question teaches nothing. After the update, the next 32 questions are answered by the updated model. One epoch is 210 updates (6,720 question groups, 53,760 answers).")
P("**Random-score control.** We ran GRPO once more with the same settings, but a coin flip gave each answer its score of 1 or 0. This tests whether the right-or-wrong signal causes the GRPO gain. The answer is not checked. If the gain came from the training procedure itself (more sampling, longer answers, more updates), this run would gain too.")

H2("3.4 Hyperparameters and how we chose them")
P("Table 2 gives the final settings. For each method we tried several learning rates (and, for SFT, epoch counts) and kept the setting with the highest validation solve rate. We extended the learning-rate lists for DPO and GRPO when the smallest values left the model almost unchanged. For example, our first GRPO run at 1e-6 moved the model very little, so we tried 3e-6 and 1e-5 and kept 1e-5. Each final setting was then trained with three seeds (three runs), and we report the mean. The three runs of a version use the same settings and differ only in the seed.")
TABLE("Table 2. Final training settings (all methods: full fine-tuning, bf16, gradient checkpointing, cosine or constant learning-rate schedule with a short warm-up, AdamW).", [
    ["Setting", "SFT", "DPO", "GRPO"],
    ["Training data", "6,725 reference solutions", "10,014 fixed pairs", "6,725 questions, 8 new answers each"],
    ["Learning rate", "5e-6", "1e-5", "1e-5"],
    ["Epochs (updates)", "2 (212)", "2 (314)", "1 (210)"],
    ["Batch per update", "64 examples", "64 pairs", "32 questions × 8 answers"],
    ["Method-specific", "loss on solution words only", "β = 0.1, frozen reference", "KL β = 1e-4, temperature 1.0"],
    ["Answer length cap", "1,024", "1,024", "1,024"],
    ["Settings tried", "9 (3 rates × 3 epochs)", "5 rates", "3 rates"],
    ["Hardware", "lab RTX PRO 6000, 96 GB", "lab RTX PRO 6000, 96 GB", "rented H100, 80 GB, vLLM"],
], [1.3, 1.6, 1.6, 2.0])
P("SFT stops at 2 epochs because more training on the reference solutions lowered the validation score; the model memorizes the solutions (Section 4.2). GRPO uses one epoch. Over that epoch, 54% of the question groups had all 8 answers right (3,646 of 6,720 in run 2), and such groups give no signal. We did not test a second GRPO epoch.")

H2("3.5 Evaluation")
P("**Exact-match solve rate.** For each test question the score is 1 if the final number equals the gold answer, else 0. The solve rate is the percentage of 1s. We report one decimal and the mean of three runs.")
P("**Significance.** Two models answer the same questions, so we use the exact McNemar test [@mcnemar]. It ignores questions where both models agree. It counts the questions that only model A solves (*b*) and only model B solves (*c*). If the two models are equally good, *b* and *c* differ only by chance, like heads and tails of a fair coin. The test gives the probability (p) of a split at least as uneven as the one we see. We call a change significant if p < 0.05, and we test each run separately.")
P("**Reasoning checks.** The solve rate checks only the final number. We use three further checks:")
BULLETS([
    "**Arithmetic script.** A script finds each written calculation of the form \"a op b = c\" and recomputes it. We validated it on the 1,319 GSM8K test reference solutions, where the dataset marks each calculation. There it finds 80.3% of the marked steps, gives false alarms on 0.1% of steps (3 of 3,585) and catches 86.0% of 500 errors that we planted. Its error counts are therefore a lower bound.",
    "**LLM judge.** Claude Haiku 5.5 [@anthropic] reads the question, a reference and the model's answer. It grades the reasoning step by step with a fixed rubric: 2 fully valid, 1 partly correct (right approach, a local flaw), 0 invalid. It does not know which model wrote the answer. It graded every test answer of every run of the base model, SFT, DPO and GRPO: 37,930 answers.",
    "**Hand grading.** We sampled 300 answers, 75 from each of four systems (the base model and run 1 of SFT, DPO and GRPO). Each 75 has 50 answers with the right final number and 25 with a wrong one. Two of us graded each answer with the same rubric, blind to the system, and the third settled the 36 disagreements. The settled grade is the *consensus*.",
])
P("To compare the judge with people we use the three-class confusion matrix and per-class precision, recall and F1. For a class such as \"fully valid\", *precision* is the share of the judge's \"fully valid\" grades that people also gave as fully valid. *Recall* is the share of the people's fully valid answers that the judge also found. F1 is their harmonic mean. We also report Cohen's kappa [@cohen], κ = (p_o − p_e)/(1 − p_e). Here p_o is the observed agreement, and p_e is the agreement expected by chance from how often each grader uses each grade. For the two human graders, p_o = 0.880 and p_e ≈ 0.48, so κ = (0.880 − 0.48)/(1 − 0.48) ≈ 0.77. Kappa from 0.61 to 0.80 is called substantial agreement [@landis].")

H2("3.6 Software, hardware and cost")
P("We used PyTorch [@paszke], Hugging Face Transformers [@wolf] and TRL 1.14.2 [@trl] for all training. vLLM [@kwon] sampled the GRPO answers on the same GPU, and Modal [@modal] supplied the rented H100. SFT, DPO and all test scoring ran on the lab GPU. GRPO did not fit our lab setup, because vLLM does not run on Windows, so it ran on a rented H100 at about $4 per run. Statistics use SciPy and statsmodels. The arithmetic script uses only the Python standard library.")

# ---------------------------------------------------------------- 4 results
H1("4. Results")
H2("4.1 Main result")
FIGURE("fig3_main.png", 5.6, "Fig. 3. Exact-match solve rate on the three test sets and pooled, mean of three runs. SFT here is SFT on the reference solutions; DPO is the first DPO setup.")
P("Fig. 3 shows the main comparison. GRPO has the highest solve rate on every test set: +13.0 points on GSM8K test, +5.0 on SVAMP and +6.7 on ASDiv. Over all 3,793 questions it reaches 84.0%, against 75.3%. Its three runs give 84.4, 83.8 and 83.9, so the result does not depend on one lucky run. DPO gains 5.4 points on GSM8K test, where its training questions come from. But it loses 4.2 points on SVAMP and does not change ASDiv (76.7% pooled; runs 75.0, 78.4 and 76.6). SFT on the reference solutions is lower than the base model on all three sets (72.1% pooled). Table 3 gives the McNemar tests.")
TABLE("Table 3. Exact McNemar test against the base model, p-value for runs 1 / 2 / 3. \"<.001\" means p < 0.001.", [
    ["Method", "GSM8K test (1,319)", "SVAMP (300)", "ASDiv (2,174)"],
    ["GRPO (higher)", "<.001 / <.001 / <.001", "0.105 / 0.010 / 0.193", "<.001 / <.001 / <.001"],
    ["DPO", "0.056 / <.001 / <.001 (higher)", "0.053 / 1.0 / 0.017", "0.092 / 0.79 / 0.60"],
    ["SFT, reference solutions (lower)", "0.012 / 0.013 / 0.002", "<.001 / <.001 / <.001", "0.014 / 0.042 / 0.074"],
    ["GRPO, random score (1 run)", "0.022 (higher)", "0.29", "0.095"],
], [2.0, 1.75, 1.45, 1.45], hi_cells={(1, 1), (1, 3)})
P("The GRPO gain is significant on GSM8K and ASDiv in every run. On SVAMP it is significant in one of three runs. SVAMP has only 300 questions: there, a 5-point gain is about 15 questions, and the McNemar test needs a large uneven split before it can rule out chance. The SVAMP gain has the same direction in all three runs, but we cannot call it proven.")

H2("4.2 SFT: why it fell short, and what fixed it")
P("SFT on the reference solutions learned the format of the dataset: 99% of its answers end with the \"#### n\" line, and they are about half as long as the base model's. It did not learn to solve more problems. To find out why, we gave the base model the first half of each question's words, with no instruction, and let it continue. Table 4 shows the result.")
TABLE("Table 4. Memorization probe on the base model: share of questions whose second half the model writes word for word (500 random questions per set; 300 for SVAMP).", [
    ["Question set", "Exact second half", "Mean share reproduced before the first mismatch"],
    ["GSM8K train", "89.0%", "94.4%"],
    ["GSM8K test", "0.0%", "4.7%"],
    ["SVAMP", "1.0%", "12.7%"],
    ["ASDiv", "3.8%", "15.6%"],
], [1.6, 1.5, 3.1])
P("The base model writes the second half of 89% of the GSM8K training questions word for word, and of no GSM8K test question. So the GSM8K train split was in its pretraining data. SFT trains on text that the model has already seen, so it adds little new information and changes mainly the style. Our explanation, which the probe supports but does not prove, is that the short reference style then causes errors. On the 48 SVAMP questions that the base model solves and SFT misses, SFT's two or three short lines often use the wrong operation or a number the question does not need. The probe also shows that our validation questions, which come from the same train split, are memorized too. This is why we use validation only to choose settings and report test sets only.")
P("We then changed the SFT data. The base model answered each training question 8 times, and we kept only its own right answers (25,924 answers for 6,062 questions), as in rejection-sampling fine-tuning [@yuan]. With these targets, more training helped instead of hurting. SFT on its own right answers reached 77.2% pooled (three runs). For this version we chose new settings on validation: learning rate 1e-5 and 3 epochs. It is above the base model on every set and significant on GSM8K in all three runs (p = 0.0005, 0.002, 0.031). Note that this version uses the right-or-wrong check to choose its data, so it is no longer pure imitation of reference solutions.")

H2("4.3 DPO and what else we tried")
FIGURE("fig4_versions.png", 5.1, "Fig. 4. Every version that we trained, pooled over all 3,793 test questions. Light bars are single runs. The dashed line is the base model.")
P("DPO gave a small pooled gain. We tried four changes (Fig. 4). Using every distinct pair (32,218 pairs, 3× more) with plain DPO made the answers long, and 10.3% of them reached the 1,024 cap. This version lost on validation, so we dropped it. With the likelihood term of Pang et al. [@pang] added to the loss, the same pairs gave 77.4% over three runs (learning rate 1e-5, 1 epoch, chosen on validation). A second DPO round on fresh pairs, sampled from the trained DPO model, gave 75.7% (one run): it gained on SVAMP and ASDiv but lost on GSM8K. Starting DPO from our better SFT model, with new pairs from that model and the likelihood term, gave 78.4% (one run), our best DPO. This run used the DPO settings of Table 2. No DPO version came within 5 points of GRPO. In the main DPO runs, 2% or fewer of the answers reached the cap, so answer length does not explain the main DPO result.")

H2("4.4 GRPO: the control test and how the model changed")
P("The random-score control used the same questions, settings and number of updates as GRPO. It reached 76.9% pooled, against 84.0% for GRPO and 75.3% for the base model. On GSM8K test it is 3.0 points above the base model (p = 0.022), so the procedure alone gives a small gain there. But of GRPO's 13.0-point GSM8K gain, about 10 points appear only when the score checks the answer. The control has one run.")
P("During training, the share of right sampled answers rose from 64.1% in the first updates to 87.0% in the last (run 1). The model became very confident: the entropy of its word choices fell to 0.09 by the end. This did not harm the sets that GRPO never trained on, which improved too. In run 2, of 6,720 question groups, 2,831 had mixed right and wrong answers, 3,646 were all right and 243 were all wrong. Only the mixed groups teach the model.")
TABLE("Table 5. Answers of the trained models to the marbles question of Section 1.1 (base model answer: 4, wrong).", [
    ["After SFT (right, 27)", "After DPO (right, 27)", "After GRPO (right, 27)"],
    ["Dallas had 21+4 = 25 marbles. Mazie gave 52-25 = 27 marbles to Darla. #### 27",
     "... Mazie gave 52 - 25 = 27 marbles to Darla. Mazie gave Darla 27 marbles. The final numeric answer is: 27",
     "1. Mazie starts with 52 marbles. 2. Dallas received 21 + 4 = 25. 3. Mazie gave Darla 52 - 25 = 27."],
    ["Short; copies the dataset format (≈100 word pieces)", "Long; repeats the result (≈230)",
     "Numbered steps from the given facts (≈180)"],
], [2.15, 2.15, 2.15], size=9)
P("Each method learned its own way of writing (Table 5). The reward never asked GRPO for numbered steps; it checked only the final number. Our explanation is that answers with clear steps were right more often, so this style got positive advantages and grew. The answer ending was not stable across runs. Run 1 of GRPO ended about 70% of its answers with \"#### n\", and runs 2 and 3 never did, at the same solve rate.")

H2("4.5 Is the reasoning valid? Three checks")
TABLE("Table 6. Reasoning checks, pooled over all 3,793 test questions, mean of three runs.", [
    ["System", "Exact-match solve rate", "Judge: fully valid (grade 2)", "Script: steps computed right",
     "Script: answers with a wrong calculation"],
    ["Base model", "75.3", "74.9", "98.3", "1.8"],
    ["SFT (reference solutions)", "72.1", "68.8", "97.5", "4.0"],
    ["DPO", "76.7", "74.0", "97.9", "2.2"],
    ["GRPO", "84.0", "81.7", "98.7", "1.4"],
], [1.65, 1.1, 1.25, 1.2, 1.3], hi_cells={(4, 1), (4, 2), (4, 3), (4, 4)})
P("**Arithmetic script.** 97.5% to 98.7% of the written calculations are right for every system, so the models rarely fail at arithmetic itself; most errors are a wrong setup. GRPO has the fewest answers with a wrong calculation (1.4%) and SFT the most (4.0%). Because the script catches 86% of planted errors, the true counts can be slightly higher, but the same script checks every system.")
P("**LLM judge.** GRPO has the highest share of fully valid reasoning on every test set: 75.2 against 64.5 on GSM8K test, 75.3 against 72.0 on SVAMP and 86.5 against 81.6 on ASDiv. Pooled, it is 81.7% against 74.9%. The reward checked only the final number, yet the pooled share of valid reasoning rose by 6.8 points, against 8.7 points for the solve rate. So GRPO did not reach most of its extra right answers by shortcuts. SFT has the lowest share on every set.")
P("**Hand grading, and how far we can trust the judge.** The two human graders agreed on 264 of 300 answers (88.0%, κ = 0.77). The judge agreed with the consensus on 85.3% (κ = 0.71). Both values are substantial agreement [@landis]. For these figures we apply one rule that all three graders agreed on. Some base and DPO answers end with a leftover sentence from pretraining text (\"You are an AI assistant that helps people find information\"). It contains no number and is not part of the reasoning, so we grade it as no flaw. Without this rule, four DPO answers change grade and the judge agrees on 84.0% (κ = 0.68).")
FIGURE("fig5_confusion.png", 3.2, "Fig. 5. Judge grade against human consensus grade, 300 answers. Each row adds to 100%. The diagonal is agreement.")
TABLE("Table 7. Per-class precision, recall and F1 of the judge, with the human consensus as the truth (300 answers).", [
    ["Class (human count)", "Precision", "Recall", "F1"],
    ["Fully valid, 2 (203)", "97.9", "94.1", "96.0"],
    ["Partly correct, 1 (40)", "50.0", "25.0", "33.3"],
    ["Invalid, 0 (57)", "64.7", "96.5", "77.5"],
    ["Macro average", "70.9", "71.9", "68.9"],
], [2.2, 1.2, 1.2, 1.2], hi_cells={(1, 1), (1, 2), (1, 3)})
P("Fig. 5 and Table 7 show where the judge can be trusted. Read Fig. 5 row by row. Of the 57 answers that people graded invalid, the judge also graded 55 invalid (96.5%), so it rarely lets a bad answer pass. Of the 203 answers that people graded fully valid, the judge also gave 191 a 2 (94.1%). The weak row is the middle one: of the 40 answers that people graded partly correct, the judge graded 28 invalid (70.0%) and only 10 partly correct (25.0%). The judge is stricter than people with half-right answers. This one cell explains the low precision of the invalid class (64.7%): 28 of the 85 answers that the judge called invalid were partly correct to people. It also explains the low recall of the partly correct class (25.0%).")
P("For this reason our judge figures use only the share of grade 2. For that class the judge is reliable. When it says fully valid, people agree 97.9% of the time (precision). It finds 94.1% of the answers that people call fully valid (recall), F1 96.0. If we merge the two lower grades into \"not fully valid\", the two graders agree on 94.7% of answers. The judge then agrees with the consensus on 94.7% (κ = 0.88). The hand grades also check GRPO directly: all 50 of its graded right answers had valid reasoning (0 of 50 flawed; 95% interval 0% to 7.1%).")

H2("4.6 Cost and time")
TABLE("Table 8. Real wall-clock hours per method, from making data to the final test runs.", [
    ["Method", "Making data", "Choosing settings", "Final runs (a)", "Testing", "Total", "One training run"],
    ["SFT (lab GPU)", "-", "0.8", "0.2", "1.0", "2.0 h", "5.5 min"],
    ["DPO (lab GPU)", "5.1", "2.9", "1.2", "1.5", "10.7 h", "35 min (+ sampling)"],
    ["GRPO (rented H100)", "-", "3.4", "1.8", "1.5", "6.7 h", "55 min, about $4"],
], [1.45, 0.8, 0.95, 0.75, 0.65, 0.6, 1.3])
P("(a) Runs 2 and 3; run 1 is the chosen tuning run. The GRPO random-score control took 1.3 h more.", size=9)
P("DPO took the longest. Half of its time was sampling its pairs with standard generation on the lab GPU (5.1 h for 53,800 answers, about 2.7 s per question). With vLLM on an H100 the same 53,800 answers took under 10 minutes. One GRPO run took about 55 minutes for 6,725 questions with 8 answers each, about 0.5 s per question. At this rate, a linear estimate for one million training questions is about 136 H100 hours, or about $540 at $3.95 per hour. To answer, all models cost the same because they have the same size. A full test run of 3,793 questions takes 15 to 26 minutes, 0.2 to 0.4 s per question. The judge calls cost about $8 in total.")

# ---------------------------------------------------------------- 5 discussion
H1("5. Discussion")
P("**What the results mean.** The three methods differ mainly in where their training signal comes from. SFT on reference solutions learns from text that this model had already memorized, so it learned a style and lost ground. SFT improved only when its targets were the model's own right answers, which adds the right-or-wrong check. DPO learns from a fixed set of the starting model's mistakes. Our explanation for its small gain, which we did not prove, is that its pairs do not follow the model as it changes. Once the model has learned to avoid a mistake, the pair about that mistake has little left to teach. Fresh pairs gave a mixed result in one run, so this remains a hypothesis. GRPO checks fresh answers of the current model at every update, so its signal always matches what the model does now. The random-score control shows that this signal, not the procedure, gives most of the gain.")
P("**Significance.** The GRPO gain is large (8.7 points pooled), consistent over three runs, and significant on GSM8K and ASDiv in every run. It also holds on SVAMP and ASDiv, which share no questions with training and which the model had not memorized. On SVAMP the direction is the same in all runs, but 300 questions are too few to prove a 5-point change in each run. The reasoning checks agree with the solve rate: GRPO's extra right answers have valid reasoning by the judge, by the arithmetic script and by hand.")
P("**Implications.** For a task with a checkable answer, a small model can improve a lot from a simple right-or-wrong rule. It needs no worked solutions and no trained reward model. Worked solutions can even hurt when the model has already seen them. A practical point is that the cost of the online methods is mostly answer generation, so a fast sampler such as vLLM decides the training time.")
P("**Limitations.** (1) One model of 1.5B parameters, and grade-school math only. (2) GRPO ran on a different GPU from SFT and DPO, so times are indicative. (3) The random-score control, the DPO variants after SFT and on fresh pairs, and GRPO after SFT have one run each. (4) The answer reader can still misread some answers. This affects all models, and GRPO's answers depend on it least, because GRPO learned to end on the answer under the first reader. (5) The hand-graded sample has 50 right answers per system, so a flaw rate below a few percent cannot be measured. (6) The judge is weak on partly correct answers, so we do not report that class.")
P("**Recommendations.** For SFT, use new questions that the model has not seen, or the model's own checked answers. For DPO, make fresh pairs from the current model at each round; with vLLM this costs minutes, not hours. For GRPO, add harder questions: over one epoch more than half of the groups were all right and taught nothing, so harder questions would bring back mixed groups. We also recommend more runs of the one-run variants, a larger SVAMP-style test set for more statistical power, and a judge rubric with clearer rules for partly correct answers.")

# ---------------------------------------------------------------- 6 conclusion
H1("6. Conclusion")
P("We trained Qwen2.5-1.5B (base) with SFT, DPO and GRPO on the same GSM8K questions and tested it on 3,793 unseen questions. GRPO raised the exact-match solve rate from 75.3% to 84.0%, significantly on GSM8K and ASDiv in every run. The best SFT version, trained on the model's own right answers instead of the reference solutions, reached 77.2% over three runs. The best DPO version over three runs used every distinct answer pair and added a likelihood term to the loss, and it reached 77.4%. DPO that started from this SFT model reached 78.4% in one run. A random-score control showed that most of the GRPO gain comes from scoring fresh answers right or wrong. An arithmetic script, an LLM judge and 300 hand-graded answers showed that GRPO's extra right answers come with valid reasoning. For math reasoning in a small model, rewarding the final answer and letting the model find the steps worked better than copying worked solutions or learning from fixed answer pairs.")

# ---------------------------------------------------------------- references
H1("References")
for i, k in enumerate(order, 1):
    p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(1)
    p.paragraph_format.left_indent = Inches(0.35); p.paragraph_format.first_line_indent = Inches(-0.35)
    r = p.add_run(f"[{i}]\t{REFS[k]}"); r.font.size = Pt(11)
unused = [k for k in REFS if k not in order]
if unused:
    raise SystemExit(f"references never cited: {unused}")
doc.save(OUT)
print("saved", OUT, "refs", len(order))





