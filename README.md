# SFT vs DPO vs GRPO for Mathematical Reasoning

EDS 6352 (Natural Language Processing), Fall 2026, Team 11: Chandra Rup Daka, Ashrith Vadde, Sai Shreya Reddy Pasam.

We fine-tune **Qwen2.5-1.5B (base)** on the GSM8K training questions with three post-training methods and compare
them with the base model on the exact-match solve rate and on the quality of the written reasoning.

**Start here:** open `Team11_SFT_DPO_GRPO.ipynb` and run all cells. It installs the packages, downloads the data
and the model beside the notebook, and runs every stage. With `RUN_FULL = False` (default) it is a quick check of
about 20 minutes on one GPU; with `RUN_FULL = True` it is the full study of the report.

| System | Training signal | Code |
|---|---|---|
| Base | Qwen2.5-1.5B, no fine-tuning | - |
| SFT | GSM8K reference solutions (learning rate and epochs chosen on validation) | `src/train_sft.py` |
| DPO | Pairs of right and wrong answers sampled from the base model (8 per question) | `src/build_dpo_data.py`, `src/train_dpo.py` |
| GRPO | Score 1 for a right final number, else 0 (8 answers per question) | `src/train_grpo.py` |

Training uses 90% of the GSM8K train split (6,725 questions, fixed seed); the other 10% (748) is the validation
split, the only data used to choose settings. Testing uses GSM8K test (1,319), SVAMP (300) and the numeric-answer
questions of ASDiv (2,174). SFT, DPO and GRPO are each trained with three seeds.

## Main result (exact-match solve rate, %, corrected answer reader, mean of 3 runs)

| System | GSM8K | SVAMP | ASDiv | All 3,793 |
|---|---|---|---|---|
| Base | 64.8 | 76.3 | 81.5 | 75.3 |
| SFT | 61.0 | 66.0 | 79.6 | 72.1 |
| DPO | 70.2 | 72.1 | 81.2 | 76.7 |
| GRPO | 77.8 | 81.3 | 88.2 | 84.0 |

Reproduce from saved answers: `python -m src.stats_v2`.

## Code map

| Stage | Code |
|---|---|
| Data download | `scripts/download.py` |
| Prompt, answer reader, data splits | `src/common.py` |
| Base model, SFT sweep, DPO pairs and check, 3 seeds, evaluation | `src/run_study_b.py` |
| GRPO training (Linux + vLLM; we used Modal H100s) | `src/train_grpo.py`, `cloud/modal_grpo.py`, `cloud/run_grpo.sh` |
| Follow-up versions | `src/run_study_b2.py`, `src/run_study_b3.py`, `src/run_study_b4.py` |
| Greedy evaluation | `src/evaluate.py`, `src/generation.py` |
| Solve rates and McNemar tests | `src/stats_v2.py` (corrected reader), `src/stats_b.py` (first reader) |
| Memorization probe | `src/memorization_probe.py` |
| Arithmetic checker | `src/arith_check.py` |
| LLM judge (Claude Haiku 5.5) | `src/judge.py`, `src/judge_prompt.md`, `src/judge_summary_b.py` |
| Human grading sample (also the sample the judge is compared on) | `src/build_audit.py`, `src/audit_page/template.html` |

The code that only drew the report figures and built the report document is not part of the code submission.
`src/run_study.py` belongs to the first setup with Qwen2.5-1.5B-Instruct, which we dropped (see the report,
Section 1.4).

Hardware: NVIDIA RTX PRO 6000 Blackwell Max-Q (96 GB) for SFT, DPO and evaluation; Modal H100 for GRPO.
PyTorch 2.11 + CUDA 12.8, Transformers 5.19, TRL 1.14. Pinned packages: `requirements_core.txt`.
