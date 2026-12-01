# SFT vs DPO vs GRPO for Mathematical Reasoning

EDS 6352 (Natural Language Processing), Fall 2026, Team 11: Chandra Rup Daka, Ashrith Vadde, Sai Shreya Reddy Pasam.

We fine-tune **Qwen2.5-1.5B-Instruct** on GSM8K with three post-training methods and compare them with the untuned
model on both final-answer accuracy and the quality of the written reasoning.

| System | Training signal | Code |
|---|---|---|
| Baseline | Qwen2.5-1.5B-Instruct, no fine-tuning | – |
| SFT | GSM8K reference solutions (learning rate and epochs chosen on a held-out validation split) | `src/train_sft.py` |
| DPO | Pairs of correct vs incorrect answers sampled from the base model (8 per question) | `src/build_dpo_data.py`, `src/train_dpo.py` |
| GRPO | Reward 1 for a correct final number, 0 otherwise (8 answers per question) | `src/train_grpo.py` |

Training uses 90% of the GSM8K train split (fixed seed); the other 10% is the validation split. Evaluation uses GSM8K
test (1,319), SVAMP test (300) and the numeric-answer subset of ASDiv (2,174). Each method is trained with three seeds.

## Evaluations
1. **Final-answer accuracy** with format compliance, response length, training time and peak GPU memory; paired McNemar
   tests against the baseline with Holm correction (`src/evaluate.py`, `src/analyze.py`).
2. **Human reasoning audit**: 75 correct and 25 incorrect responses per system, blinded, each graded 0/1/2 by two team
   members with the third resolving disagreements; weighted Cohen's kappa and Krippendorff's alpha
   (`src/build_audit.py`, `src/audit_page/template.html`).
3. **Arithmetic step checker**: extracts explicitly written calculations (including GSM8K `<<a*b=c>>` markers and LaTeX)
   and recomputes them with a restricted parser; validated on GSM8K reference solutions and against hand-identified
   steps (`src/arith_check.py`).
4. **LLM judge**: Claude Haiku 5.5 through the Anthropic Message Batches API grades every solution step by step with the
   same rubric; its prompt is tuned on hand-graded validation responses, frozen, then checked against the 400 adjudicated
   human grades (`src/judge.py`, `src/judge_prompt.md`). Responses are split into numbered steps the same way for humans
   and the judge (`src/steps.py`).

## Setup (Windows, no admin rights needed)
```powershell
uv venv .venv --python 3.11
uv pip install --python .venv\Scripts\python.exe torch --index-url https://download.pytorch.org/whl/cu128
uv pip install --python .venv\Scripts\python.exe -r requirements.txt
.venv\Scripts\python.exe scripts\download.py        # datasets -> data/, base model -> models/
```

## Running
```powershell
.venv\Scripts\python.exe -m src.run_study           # baseline, SFT sweep, DPO data, 3 seeds x 3 methods, evaluation (~16 h on one 96 GB GPU)
.venv\Scripts\python.exe -m src.arith_check validate
.venv\Scripts\python.exe -m src.build_audit         # blinded grading sample + page
.venv\Scripts\python.exe -m src.judge pilot --set full --systems baseline --n 10   # needs ANTHROPIC_API_KEY
.venv\Scripts\python.exe -m src.analyze             # tables -> study/report/
```
`run_study` skips finished stages, so it can be restarted after an interruption. Outputs (checkpoints, predictions,
reports) go to `study/`, which is not committed.

`proposal/` holds the revised project proposal. `presentation/` holds the final deck, its generator and the design brief for it. `run_all.ps1` and `src/compare.py` are from the initial single-seed
setup run.

Hardware: NVIDIA RTX PRO 6000 Blackwell Max-Q (96 GB), PyTorch 2.11 + CUDA 12.8, TRL 1.14, Transformers 5.19.
