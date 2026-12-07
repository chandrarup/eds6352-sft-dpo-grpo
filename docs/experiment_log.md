# Experiment log

EDS 6352, Team 11: Comparing SFT, DPO, and GRPO for Mathematical Reasoning.

A running record of what was run, what it showed, and what was decided, written for the report. Newest entries are at the bottom. Numbers are exact-match solve rates in percent unless stated. Every entry names where its numbers live in the repository.

## Fixed setup (unless an entry says otherwise)

- **Data:** GSM8K train split cut 90/10 with seed 1234 into 6,725 training and 748 validation questions. Test sets: GSM8K test (1,319), SVAMP (300), ASDiv numeric (2,174). SVAMP and ASDiv are never trained on.
- **Models:** Part A starts from Qwen2.5-1.5B-Instruct; Part B starts from Qwen2.5-1.5B (base). Full fine-tuning: all weights in all 28 layers are updated (about 1.5 billion parameters), no adapters, nothing frozen.
- **Software:** TRL 1.14.2 on every machine. Lab machine: PyTorch 2.11, Transformers 5.19. Cloud container: PyTorch 2.13, Transformers 5.24, vLLM 0.30.
- **Hardware:** lab GPU is an RTX PRO 6000 Blackwell Max-Q, 96 GB. Cloud GRPO runs on a Modal H100, 80 GB.
- **Scoring:** greedy decoding, one shared answer reader (`src/common.py`). All final scoring runs on the lab GPU.

---

## 1. Part A: Instruct model (October 2026, finished)

Three seeds per method from Qwen2.5-1.5B-Instruct, chat prompt, 512-token cap, repetition penalty 1.1 (inherited from the model's config).

| System | GSM8K test | Note |
|---|---|---|
| Baseline (no training) | 68.5 | SVAMP 80.7, ASDiv 84.1, validation 80.1 |
| SFT | 55.9 ± 0.9 | answers half as long (141 vs 283 tokens) |
| DPO | 69.3 ± 0.3 | pair accuracy about 67% |
| GRPO | 69.3 ± 0.2 | KL to start model ended at 0.0015; reward 0.69 to 0.74 |

**Finding:** almost no movement from DPO and GRPO, and a drop from SFT.
**Files:** `study/report/results.md`, `study/eval/*/summary.json`, `study/train_stats_all.json`.

## 2. Why Part A was flat (Nov 26)

- The Qwen2.5 technical report says the Instruct model was already post-trained by Qwen with SFT, then DPO, then GRPO. Our three methods were being applied to a model that had already had them.
- The Instruct model scores 80.1 on our validation questions (cut from GSM8K train) and 68.5 on GSM8K test, which suggests earlier exposure to the training questions.
- Our GRPO settings were conservative: KL penalty 0.04, 16 questions per update, 512-token cap.

**Decision:** add Part B, starting from the base model that has had no post-training. Part A is kept as a comparison. Control 2 (re-training Instruct with the new GRPO settings) was considered and dropped by the team lead on Nov 26, so the report cannot separate "starting model" from "changed settings" as the cause of any Part A / Part B difference.

## 3. Base model needs a plain prompt (Nov 26)

| Prompt | GSM8K test |
|---|---|
| Chat format | 9.9 (1,119 of 1,319 answers ran to the cap, looping) |
| Plain "Question: ... Answer: Let's think step by step." | 55.1 |

The base model never learned the chat markers. Part B uses the plain prompt, stop strings, and a rule that cuts the answer after the line stating the final number.
**Files:** `study/eval/base_pt_chatprompt/`, `study/eval/base_pt/`.

## 4. Published reference (Nov 26)

SimpleRL-Zoo (arXiv 2503.18892) reports the same base model going from 55.7 to 74.4 on GSM8K with GRPO and a right/wrong reward. Their setup differs from ours: trained on hard MATH problems, answers up to 8,192 tokens, 1,024 questions per update, KL coefficient 1e-4, their own prompt, no repetition penalty. It is a reference point, not a target we promised to match.

## 5. Pre-run review and local dry runs (Nov 26)

Every training script was run for a few steps on the lab GPU before any cloud spend.

- **SFT from base, 25 steps:** all 100 validation answers ended in `#### n` and stopped.
- **DPO pairs from base (109 pairs):** no wrong labels, no leftover text, prompt tokens line up with training tokens.
- **Problems found and fixed:** DPO sampling ran out of memory at batch 512 with the 1,024 cap (now 256); the repetition penalty was being read from each checkpoint's config file (now set in code); the GRPO cost estimate was too low.
- **Rules written down before running:** GRPO seed 1 runs alone and must gain 3 points on validation before seeds 2 to 3 and the random-reward control start; otherwise one repeat at learning rate 3e-6.

**Files:** `docs/base_track_plan.html`.

## 6. Base model baseline, penalty on (Nov 26)

Plain prompt, repetition penalty 1.1. The 512 and 1,024 caps give identical scores.

| GSM8K test | Validation | SVAMP | ASDiv |
|---|---|---|---|
| 55.1 | 67.8 | 72.0 | 73.2 |

Strict score (answer given in the requested `#### n` form): about 0. The base model does not follow the format.
**Files:** `study/eval/penalty_1.1/b_base/summary.json`.

## 7. Where GRPO runs (Nov 26)

- **Runpod, RTX 6000 Ada 48 GB ($1.09/h):** ran out of memory at 16 answers per pass. Pod terminated after $0.39.
- **Lab GPU:** three attempts at the Part B GRPO settings did not finish one update in 8 minutes; the 96 GB filled each time, even with stop strings and the key-value cache enabled. Not usable for GRPO as things stand.
- **Runpod H100 NVL ($2.59/h):** sold out before the pod could be created.
- **Modal H100 ($3.95/h):** started in 3 seconds once a payment method was on file. Chosen.

## 8. GRPO smoke test on Modal H100 (Nov 26): passed

15 real updates, Part B settings (32 questions x 8 answers per update, KL 0.0001, 1,024 cap, temperature 1.0, learning rate 1e-6).

| Check | Result |
|---|---|
| Time per update | 22.3 s, so 210 updates take about 1.3 h (about $5 per run) |
| Solve rate while sampling, first batch | 0.48 (local sampling gave about 0.51) |
| Answers reaching the 1,024 cap | 0.5% |
| Questions with mixed right and wrong answers | 399 of 480 |
| Token and probability lists aligned | every update |
| Memory with every answer forced to 1,024 tokens | 59 GB training plus about 20 GB generator, on 80 GB |

**Decision:** 32 questions per update, 1 pass (210 updates). The larger option (64 x 2 passes) would cost about $10 per run and, with a possible repeat, exceed the $55 Modal credit.
**Files:** `study/logs/modal_smoke.out`, `cloud/modal_grpo.py`, `cloud/smoke_test.sh`.

## 9. SFT sweep on validation, penalty on (Nov 26)

Nine settings from the base model. Base model on the same questions: 67.8.

| Learning rate | 1 epoch | 2 epochs | 3 epochs |
|---|---|---|---|
| 5e-6 | 65.1 | 65.2 | 66.3 |
| 1e-5 | 66.2 | 66.0 | 66.4 |
| 2e-5 | **66.6** | 66.2 | 64.3 |

No setting beats the base model. SFT answers are in the `#### n` form and about half as long (81 vs 165 tokens).
**Files:** `study/eval/penalty_1.1/b_sweep/`, `study/eval/penalty_1.1/b_sft_sweep.json`.

## 10. The repetition penalty was costing every model about 9 points (Nov 26)

Asked why SFT did not beat the base model, we tested the decoding. Same two models, validation questions, one setting changed.

| Model | Penalty 1.1 | Penalty off (1.0) |
|---|---|---|
| Base, untuned | 67.8 | 76.7 |
| Best SFT (2e-5, 1 epoch) | 66.6 | 74.9 |

- The penalty lowers the score of any token already written. Solving a word problem means copying numbers from the question and repeating results, so the penalty causes wrong digits.
- It hurts both models by a similar amount, so it does not explain why SFT trails the base model.
- Without the penalty the base model reaches the 1,024 cap on 0.9% of validation answers (0.0% with it).

**Decision (team lead approved):** repetition penalty off for every system. The choice was made on validation before any test result under the new setting was used for a decision. Training was already unaffected: GRPO and DPO sample with the penalty off, and SFT involves no decoding.
**Consequence:** every Part A number above was produced with the penalty on and will be re-scored. The 139 hand-graded Part A answers describe the old setting.

## 11. Base versus SFT on the test sets, penalty off (Nov 26)

One SFT seed, setting picked under the old decoding. Diagnostic run; the final numbers will come from the re-picked setting and three seeds.

| Test set | Base | SFT | Difference | McNemar p |
|---|---|---|---|---|
| GSM8K (1,319) | 63.4 | 61.2 | -2.2 | 0.13 |
| SVAMP (300) | 74.7 | 71.0 | -3.7 | 0.20 |

- On GSM8K, base alone is right on 189 questions and SFT alone on 160: the two models solve different questions, with no significant net change.
- SFT's clear gain is format: 99.5% of answers in the `#### n` form against 0.2% for base, in about half the length (97 vs 188 tokens).
- Reading so far: SFT on GSM8K's own short solutions teaches this model the format but not more problem solving.
- The base model's starting point is 63.4, not 55.1, so there is less headroom than first estimated.

**Files:** diagnostic outputs only (scratch); the tracked re-run lands in `study/eval/b_base/` and `study/eval/b_sweep/`.

## 12. In progress (Nov 26, late evening)

- **GRPO seed 1** training on Modal (`b_grpo_s1`).
- **DPO sampling** from the base model on the lab GPU: 8 answers per question at temperature 1.0, no repetition penalty. A 64-question trial gave 50.6% of sampled answers correct and 61 of 64 questions with both right and wrong answers.
- **Queued on the lab GPU after sampling:** re-score base and the nine SFT settings with the penalty off, re-pick the SFT setting, DPO learning-rate check, three seeds of SFT and DPO, all evaluations.
- **Still to do:** re-score Part A with the penalty off; random-reward GRPO control; memorization probe; Part B human audit; LLM judge.

## 13. GRPO seed 1 from the base model (Nov 26): learned while sampling, no gain when scored

Modal H100, 210 updates, learning rate 1e-6, 32 questions x 8 answers per update. Training took 75.5 minutes (4,531 s), peak 59 GB on the training side, all 1,543,714,304 parameters trainable.

**During training (sampled answers, temperature 1.0, training questions):**

| Measure | First 25 updates | Middle | Last 25 updates |
|---|---|---|---|
| Solve rate of sampled answers | 48.8 | 55.3 | 60.3 |
| KL from the starting model | 0.0005 | 0.0025 | 0.0054 |
| Mean answer length (tokens) | 184 | 229 | 244 |
| Entropy | 0.60 | 0.44 | 0.38 |

Of 6,720 question groups, 5,573 had both right and wrong answers; 0.5% of answers reached the 1,024 cap.

**Scored on the 748 validation questions (greedy):**

| Decoding | Base | GRPO seed 1 | Difference |
|---|---|---|---|
| Repetition penalty 1.1 | 67.8 | 67.0 | -0.8 |
| Repetition penalty off | 76.7 | 75.8 | -0.9 |

- The sampled solve rate rose by about 11.5 points and was still rising when training ended, so the reward signal works.
- The greedy score did not move. Sampled answers (60) are still well below what greedy decoding already achieves (76.7), so GRPO has so far pulled the model's random samples toward its best answer without improving that best answer.
- Answers got longer (165 to 228 tokens when scored greedily).

**Scored on the test sets (greedy, repetition penalty off, diagnostic run):**

| Test set | Base | GRPO seed 1 | Base-only right | GRPO-only right | McNemar p |
|---|---|---|---|---|---|
| GSM8K (1,319) | 63.4 | 63.8 | 100 | 105 | 0.78 |
| SVAMP (300) | 74.7 | 75.0 | 21 | 22 | 1.00 |

No difference on the test sets either. GRPO changed fewer answers than SFT did (205 GSM8K questions flipped, against 349 for SFT), consistent with a model that has barely moved.

**Decision:** the gain is under the 3 points set in advance, so the pre-agreed repeat of seed 1 at learning rate 3e-6 was started on Modal (`b_grpo_s1_lr3e-6`). Seeds 2 to 3 and the random-reward control wait for it.
**Files:** `study/logs/modal_b_grpo_s1_train.log`, `study/logs/modal_b_grpo_s1_train_stats.json`, `study/logs/modal_b_grpo_s1_val.json`, model in `study/ckpt/b_grpo_s1/final` (not in git).

## 14. GRPO learning-rate pilots (Nov 26 to 27): GRPO beats the base model once the step size is large enough

Seed 1, same settings as entry 13 except the learning rate. The 3e-6 run is the repeat set in advance; the 1e-5 run was added as extra tuning after the team lead asked for the strongest result. All choices use validation only.

**Training (sampled answers, temperature 1.0, training questions):**

| Learning rate | Sampled solve rate, start to end | KL at end | Entropy at end | Answers at cap | Minutes |
|---|---|---|---|---|---|
| 1e-6 | 48.8 to 60.3 | 0.005 | 0.38 | 0.5% | 75.5 |
| 3e-6 | 55.2 to 73.2 | 0.025 | 0.27 | 0.4% | 71.5 |
| 1e-5 | 64.1 to 87.0 | 0.196 | 0.09 | 0.1% | 57.5 |

**Validation (748 questions, greedy, repetition penalty off, scored on the lab GPU):**

| System | Solve rate | Against base |
|---|---|---|
| Base, untuned | 76.7 | |
| GRPO 1e-6 | 75.8 | -0.9 |
| GRPO 3e-6 | 85.8 | +9.1 (41 lost, 109 gained, p = 2.6e-8) |
| GRPO 1e-5 | 88.0 | +11.3 |

1e-5 against 3e-6 on validation: 57 questions gained, 41 lost, p = 0.13 (not significant). The 1e-5 model also began using the `#### n` format without being shown it (63.6% of answers), and its answers are no longer than the base model's (171 tokens).

**Test sets for the 3e-6 pilot (scored before the learning rate was chosen; diagnostic):**

| Test set | Base | GRPO 3e-6 | Lost | Gained | McNemar p |
|---|---|---|---|---|---|
| GSM8K (1,319) | 63.4 | 72.2 | 96 | 212 | 3.3e-11 |
| SVAMP (300) | 74.7 | 78.0 | 22 | 32 | 0.22 |

- The first run failed for lack of step size, not for lack of signal: at 1e-6 the model barely moved (KL 0.005).
- The gain carries to the GSM8K test questions, which were never trained on. On SVAMP the direction is the same but not significant with 300 questions.
- Caution for the report: at 1e-5 the entropy fell to 0.09, so the model has become very confident; whether that costs anything on SVAMP and ASDiv is checked in the final evaluation.

**Decision:** learning rate 1e-5 (highest validation score). The 1e-5 pilot becomes GRPO seed 1. Seeds 2 and 3 and the random-reward control were launched on Modal with the same setting. The test scores of the 1e-5 model were not looked at before this choice.
**Files:** `study/logs/modal_b_grpo_s1_lr3e-6_*`, `study/logs/modal_b_grpo_s1_lr1e-5_*`; models in `study/ckpt/b_grpo_s1` (1e-5), `b_grpo_pilot_lr3e-6`, `b_grpo_pilot_lr1e-6`.
**Cloud cost so far:** about $18 on Modal for the smoke test and three pilots; three more runs of about $4 each are in progress.

---

## 15. GRPO seeds 2 and 3, and the random-reward control (Nov 27, 00:52 to 02:18)

All three ran on a Modal H100 with the chosen setting (learning rate 1e-5, settings "b"). Validation below was scored on Modal (greedy, penalty off); the lab GPU re-scores every model on all sets later.

| Run | Sampled reward, first 5 to last 5 updates | KL at end | Entropy at end | GSM8K validation | Train minutes |
|---|---|---|---|---|---|
| GRPO seed 1 | 64.1 to 87.0 | 0.196 | 0.09 | 88.0 | |
| GRPO seed 2 | 62.6 to 86.8 | 0.161 | 0.06 | 87.7 | 57.7 |
| GRPO seed 3 | 62.7 to 86.7 | 0.118 | 0.10 | 89.0 | 50.6 |
| Random reward (coin flip) | correctness 57.3 to 60.9 | 0.095 | 0.44 | 75.9 | 80.9 |
| Base, untuned | | | | 76.7 | |

- GRPO is stable across seeds: 87.7 to 89.0 on validation, mean 88.2, against 76.7 for the base model.
- The random-reward run used the same learning rate, updates and data, and ended at 75.9, level with the base model. The gain therefore comes from the correctness signal, not from the training procedure itself.
- With a random reward the answers drifted longer (mean 250 to 429 tokens, 15.8% reaching the 1,024 cap in the last updates), which is why that run took longer. "Level with the base model" refers to solve rate only: the random-reward model's behaviour did change (longer answers, 53.9% of them in the `#### n` format), it just did not get better at solving.
- Correction to entry 14: the `#### n` format is not something GRPO learns reliably. Seed 1 uses it in 62.7% of validation answers, seeds 2 and 3 in 0.0%, and the random-reward run in 53.9%. The correctness reward does not ask for a format, so which format a run settles on is an accident of the seed. Do not claim that GRPO learned the format.
- The lab runner now scores GRPO seeds 1 to 3 and the 3e-6 pilot on all test sets right after the base model, before the SFT and DPO stages; the random-reward model and the 1e-6 pilot are scored last.

**Files:** `study/logs/modal_b_grpo_{s2,s3,random}_*`; models in `study/ckpt/b_grpo_{s2,s3,random}`.
**Cloud cost so far:** about $32 on Modal (of $55 credit). No cloud runs are in progress.

---

## 16. Test-set scores for the base model and GRPO seeds 1 to 3 (Nov 27, 02:29 to 03:48, lab GPU)

Greedy, plain prompt, 1,024-token cap, repetition penalty off. Exact-match solve rate in percent. Lost and gained are counted against the base model on the same questions; p is from the exact McNemar test.

| Test set (n) | Base | GRPO s1 | GRPO s2 | GRPO s3 | GRPO mean | Gain |
|---|---|---|---|---|---|---|
| GSM8K validation (748) | 76.7 | 88.0 | 88.0 | 89.6 | 88.5 | +11.8 |
| GSM8K test (1,319) | 63.4 | 78.1 | 76.6 | 78.6 | 77.8 | +14.4 |
| SVAMP (300) | 74.7 | 81.3 | 83.3 | 80.0 | 81.6 | +6.9 |
| ASDiv (2,174) | 79.2 | 88.7 | 88.1 | 87.1 | 88.0 | +8.8 |

| Test set | Seed | Lost | Gained | p |
|---|---|---|---|---|
| GSM8K | s1 / s2 / s3 | 72 / 79 / 75 | 266 / 254 / 276 | 2.8e-27 / 1.5e-22 / 3.7e-28 |
| SVAMP | s1 / s2 / s3 | 18 / 19 / 22 | 38 / 45 / 38 | 0.010 / 0.0016 / 0.052 |
| ASDiv | s1 / s2 / s3 | 68 / 78 / 87 | 274 / 271 / 259 | 1.9e-30 / 4.2e-26 / 5.6e-21 |

- GRPO beats the base model on every test set and every seed. The gain is significant everywhere except SVAMP seed 3 (p = 0.052, 300 questions).
- The gain transfers to SVAMP and ASDiv, which were never used in training, so the low entropy noted in entry 14 did not cost generalisation.
- The 3e-6 pilot scored 72.2 / 78.0 / 86.1 on GSM8K / SVAMP / ASDiv, below all three 1e-5 seeds on GSM8K and ASDiv, which agrees with the learning rate chosen on validation.
- Lab re-scoring of seeds 2 and 3 on validation gives 88.0 and 89.6 (Modal gave 87.7 and 89.0); small differences come from different library versions and hardware.

**Files:** `study/eval/{b_base,b_grpo_s1,b_grpo_s2,b_grpo_s3,b_grpo_pilot_lr3e-6}/summary.json`.

---

## 17. SFT re-pick with the penalty off; DPO pairs; DPO learning-rate list extended (Nov 27, 04:00 to 06:00)

**SFT sweep, GSM8K validation, greedy, penalty off (base model: 76.7):**

| Learning rate | 1 epoch | 2 epochs | 3 epochs |
|---|---|---|---|
| 5e-6 | 74.2 | **76.5** | 75.3 |
| 1e-5 | 76.3 | 76.1 | 74.6 |
| 2e-5 | 74.9 | 75.1 | 73.5 |

- New SFT pick: 5e-6, 2 epochs (76.5). Under the old decoding the pick was 2e-5, 1 epoch.
- No SFT setting beats the base model on validation; all nine sit between 73.5 and 76.5. More training (3 epochs, higher rate) lowers the score.

**DPO pairs** (sampled from the base model, 8 answers per training question, temperature 1.0): 6,725 questions, 48.2% of sampled answers correct; 5,718 questions had both a correct and a wrong answer, 344 all correct, 663 all wrong; 10,014 pairs.

**DPO learning-rate check so far (validation):** 5e-7: 76.7; 1e-6: 75.3 (training loss 0.678 against 0.693 for an untrained model, so the model barely moved). This is the same symptom as the first GRPO run.

**Decision:** added 1e-5 and 2e-5 to the DPO learning-rate list, chosen on validation like the others. The runner restarts after the 3e-6 check to pick up the longer list.
**Files:** `study/b_sft_sweep.json`, `data/study_dpo_base/dpo_stats.json`, `study/eval/b_sweep/`.

---

## 18. DPO learning-rate check, complete (Nov 27, 04:21 to 07:41)

Two epochs over 10,014 pairs (314 updates at batch 64; corrected Nov 27, this entry first said one epoch), beta 0.1, seed 1. Greedy validation, penalty off. Base model: 76.7.

| Learning rate | Final training loss (0.693 = no learning) | GSM8K validation | Mean tokens |
|---|---|---|---|
| 5e-7 | 0.690 | 76.7 | 198 |
| 1e-6 | 0.678 | 75.3 | 227 |
| 3e-6 | 0.617 | 78.1 | 220 |
| 1e-5 | 0.381 | **80.2** | 202 |
| 2e-5 | 0.228 | 76.7 | 275 |

- DPO has a clear best point at 1e-5 (+3.5 over base). Below it the model barely moves; above it (2e-5) the training loss keeps falling but the validation score drops back to the base level and answers get longer, a sign of over-fitting to the pairs.
- The original list (5e-7 to 3e-6) would have picked 3e-6 at 78.1. Extending the list was needed, as with GRPO.

**Decision:** DPO learning rate 1e-5; that run becomes DPO seed 1. Seeds 2 and 3 follow.
**Validation picture so far (seed 1):** base 76.7, SFT 76.5, DPO 80.2, GRPO 88.0.
**Files:** `study/b_dpo_sweep.json`, `study/eval/b_sweep/dpo_lr*/`, `study/logs/train_b_dpo_lr*.log`.

---

## 19. Part B main result: all four systems, three seeds, three test sets (Nov 27, 02:29 to 11:38)

Greedy, plain prompt, 1,024-token cap, repetition penalty off. Exact-match solve rate in percent; mean and standard deviation over seeds 1 to 3. Settings chosen on validation: SFT 5e-6 for 2 epochs; DPO 1e-5 for 2 epochs; GRPO 1e-5 for 1 epoch.

| System | GSM8K test (1,319) | SVAMP (300) | ASDiv (2,174) | Mean answer tokens (GSM8K) |
|---|---|---|---|---|
| Base, untuned | 63.4 | 74.7 | 79.2 | 188 |
| SFT | 61.0 ± 0.5 (61.3, 61.3, 60.5) | 66.0 ± 0.6 (65.3, 66.3, 66.3) | 79.6 ± 0.3 (79.3, 79.7, 79.9) | 99 |
| DPO | 69.9 ± 2.7 (67.3, 72.8, 69.6) | 71.8 ± 3.0 (71.3, 75.0, 69.0) | 80.6 ± 1.1 (79.3, 81.0, 81.4) | 222 |
| GRPO | 77.8 ± 1.0 (78.1, 76.6, 78.6) | 81.6 ± 1.7 (81.3, 83.3, 80.0) | 88.0 ± 0.8 (88.7, 88.1, 87.1) | 203 |
| GRPO, random reward (1 run) | 65.6 | 74.7 | 80.9 | 229 |

**Exact McNemar test against the base model, per seed (p for s1 / s2 / s3):**

| System | GSM8K | SVAMP | ASDiv |
|---|---|---|---|
| SFT | 0.15 / 0.16 / 0.043 (lower) | 0.0009 / 0.0041 / 0.0041 (lower) | 0.92 / 0.64 / 0.46 |
| DPO | 0.0071 / 4.5e-11 / 1.5e-5 (higher) | 0.24 / 1.0 / 0.068 | 0.92 / 0.040 / 0.015 (higher) |
| GRPO | 2.8e-27 / 1.5e-22 / 3.7e-28 (higher) | 0.010 / 0.0016 / 0.052 (higher) | 1.9e-30 / 4.2e-26 / 5.6e-21 (higher) |
| Random reward | 0.10 | 1.0 | 0.045 |

- **GRPO** is the only method that improves on all three test sets, by 14.4, 6.9 and 8.8 points, and with the smallest spread between seeds apart from SFT.
- **DPO** improves GSM8K by 6.5 points on average (significant for every seed) and ASDiv by 1.4 (significant for two seeds). On SVAMP it is 2.9 points lower on average, not significant for any seed. Its seeds vary most (67.3 to 72.8 on GSM8K).
- **SFT** does not improve any set. It is 2.4 points lower on GSM8K (significant for one seed), level on ASDiv, and 8.7 points lower on SVAMP (significant for all seeds). Its answers are half as long (99 tokens against 188), so it learned the short GSM8K solution style. Why that goes with a lower SVAMP score is examined in entry 22.
- **Random reward:** 65.6 / 74.7 / 80.9, within about 2 points of the base model (GSM8K p = 0.10, SVAMP p = 1.0, ASDiv p = 0.045). The 14-point GRPO gain is therefore due to the correctness reward.
- Order on GSM8K test: SFT 61.0 < base 63.4 < DPO 69.9 < GRPO 77.8.

**Files:** `study/eval/b_{base,sft_s*,dpo_s*,grpo_s*,grpo_random}/summary.json`; the random-reward validation score and the 1e-6 pilot are still being scored.

---

## 20. Controls scored; Part A re-scored with the penalty off; first figures (Nov 27, 11:09 to 13:40)

**Remaining Part B controls (lab GPU):**

| Model | GSM8K validation | GSM8K test | SVAMP | ASDiv |
|---|---|---|---|---|
| Base, untuned | 76.7 | 63.4 | 74.7 | 79.2 |
| GRPO, random reward | 75.4 | 65.6 | 74.7 | 80.9 |
| GRPO, learning rate 1e-6 | 75.8 | 63.8 | 75.0 | 79.3 |

**Part A (Qwen2.5-1.5B-Instruct, chat prompt, 512-token cap), the same ten models under both decodings.** Mean ± standard deviation over 3 seeds.

| Decoding | Test set | Baseline | SFT | DPO | GRPO |
|---|---|---|---|---|---|
| Penalty 1.1 (as first reported) | GSM8K | 68.5 | 55.9 ± 0.9 | 69.3 ± 0.3 | 69.3 ± 0.2 |
| | SVAMP | 80.7 | 73.1 ± 0.2 | 79.8 ± 0.5 | 79.3 ± 0.7 |
| | ASDiv | 84.1 | 82.2 ± 0.6 | 84.8 ± 0.6 | 85.3 ± 0.4 |
| Penalty off | GSM8K | 70.1 | 65.6 ± 0.5 | 71.9 ± 0.5 | 72.9 ± 0.6 |
| | SVAMP | 81.3 | 72.2 ± 1.3 | 82.1 ± 0.4 | 84.2 ± 0.8 |
| | ASDiv | 85.8 | 83.7 ± 0.4 | 86.2 ± 0.2 | 86.5 ± 0.2 |

- With the penalty off, the Part A GRPO models are 2.8 points above the instruct baseline on GSM8K, significant for every seed (p = 5.9e-5, 0.0072, 0.005). On SVAMP they are 2.9 points higher but not significant per seed (p = 0.052, 0.29, 0.12).
- Part A DPO is 1.8 points higher on GSM8K (significant for seed 1 only).
- SFT is below the baseline on every set in both parts and under both decodings. The penalty hurt SFT most (55.9 with it, 65.6 without).
- The method order is the same in Part A and Part B (SFT < baseline < DPO < GRPO on GSM8K), but the gaps are much larger in Part B, where the starting model is weaker (63.4 against 70.1) and the GRPO settings were stronger (KL weight 1e-4, 32 questions per update, learning rate 1e-5).

**Figures:** `python -m src.make_figures` writes `docs/figures/part_b_main.png` (four systems, three test sets) and `docs/figures/part_b_lr.png` (learning-rate checks for DPO and GRPO).
**Files:** `study/eval/a_rp1/`, `study/eval/b_grpo_random/`, `study/eval/b_grpo_pilot_lr1e-6/`.

---

## 21. Sampled decoding, secondary analysis (Nov 27, 13:45 to 17:28, lab GPU)

`src.evaluate_sampled`: 8 answers per question at temperature 1.0, no repetition penalty, same prompt, cap, seed and answer reader for every system. Seed-1 models. "Sampled" is the share of all sampled answers that are correct; "vote" takes the most common final number among the 8; "any" is the share of questions with at least one correct answer.

| Model | Test set | Greedy | Sampled | Vote | Any |
|---|---|---|---|---|---|
| Base | GSM8K | 63.4 | 37.2 | 62.5 | 81.5 |
| SFT s1 | GSM8K | 61.3 | 35.5 | 58.7 | 78.5 |
| DPO s1 | GSM8K | 67.3 | 57.4 | 75.3 | 89.8 |
| GRPO s1 | GSM8K | 78.1 | 74.1 | 82.3 | 93.3 |
| Base | SVAMP | 74.7 | 53.6 | 76.3 | 90.7 |
| SFT s1 | SVAMP | 65.3 | 51.3 | 74.3 | 90.7 |
| DPO s1 | SVAMP | 71.3 | 62.3 | 76.7 | 92.0 |
| GRPO s1 | SVAMP | 81.3 | 81.5 | 87.0 | 95.0 |

- The order base ≈ SFT < DPO < GRPO holds under every decoding rule on GSM8K.
- The methods differ most in reliability: a single sampled answer is correct 37.2% of the time for the base model, 57.4% for DPO and 74.1% for GRPO on GSM8K, while "any" differs far less (81.5 to 93.3). The base model can often reach the right answer but does so inconsistently; DPO and GRPO mainly make it consistent.
- DPO gains more under voting (+8.0 over greedy on GSM8K) than GRPO (+4.2). Under greedy decoding DPO seed 1 was below base on SVAMP (71.3 against 74.7); under voting it is level (76.7 against 76.3).
- SFT is not better than base under any rule.
- Caveats: this table is seed 1 only, and seed 1 is DPO's weakest seed under greedy decoding (67.3 against 72.8 and 69.6). Seeds 2 and 3 are being run.

**Files:** `study/eval_sampled/<model>/summary.json`.

---

## 22. Why SFT loses on SVAMP: error check (Nov 27, evening)

Compared the base model and SFT seed 1 answer by answer (greedy outputs already on disk; no new runs).

| Test set | Base wrong | SFT wrong | Base right, SFT wrong | SFT answers with no number | SFT answers ending in `#### n` | Mean tokens, base / SFT |
|---|---|---|---|---|---|---|
| SVAMP (300) | 76 | 104 | 48 | 0 | 100% | 130 / 48 |
| ASDiv (2,174) | 452 | 449 | 180 | 0 | 99.4% | 138 / 56 |
| GSM8K (1,319) | 483 | 511 | 191 | 0 | 98.9% | 188 / 100 |

- The SFT misses are not a formatting or answer-reading problem: every SFT answer contains a number and almost all end in the trained `#### n` line.
- Reading the 48 SVAMP questions that the base model solves and SFT misses: the SFT answer is two or three short lines that pick the wrong operation or use a number the question does not need (for example adding the morning emails when asked about afternoon and evening, or computing the difference correctly and then subtracting it again). The base model writes out the quantities step by step on the same questions and gets them right.
- So what SFT learned is the terse GSM8K answer style (answers 40 to 60% shorter on every set). SVAMP is built from one-step questions with distracting numbers and reworded questions, and the terse style makes more wrong-operation errors there. This is a reading of the examples, not a controlled test; a manual grade of the 48 items in the human audit would confirm it.
- A simple "computed the right value and then carried on" check (the gold number appears as the result of an equation in a wrong answer) does not separate SFT from base (7.3% against 6.0% of SVAMP answers), so SFT is not simply over-computing. The same check is high for DPO seed 1 (12.0% of SVAMP answers, 9.5% of ASDiv, 9.3% of GSM8K, against 2.0%, 2.9% and 1.4% for GRPO seed 1): DPO answers are the longest and more often pass through the right value without stopping on it. This is a heuristic count and needs the audit to confirm.

**Reproducibility:** `python -m src.stats_b` recomputes every solve rate and McNemar test in entries 16 and 19 and writes `study/b_stats.json`. Because the Part B prediction files are too large for git, it also writes `study/b_correct.json` (per-question 0/1 for every system), which is tracked.
**Figure change:** `docs/figures/part_b_main.png` is now a dot plot (one dot per seed, mean line, base as a dashed line) instead of bars starting at 50%.

---

## 23. Memorization probe: the base model has memorized the GSM8K train questions (Nov 27, evening)

`src.memorization_probe`: the model gets the first half of a question's words with no instruction or template and continues greedily. "Exact" is the share of questions whose second half comes back word for word; "prefix" is the mean share of the second half reproduced before the first mismatch; "loss" is the mean per-token negative log-likelihood of the question text (lower means more familiar). 500 random questions per set (300 for SVAMP), seed 0.

| Model | Set | Exact | First 5 words match | Prefix | Loss |
|---|---|---|---|---|---|
| Qwen2.5-1.5B base (untuned, as downloaded) | GSM8K train | 89.0% | 98.2% | 94.4% | 0.16 |
| | GSM8K validation (ours) | 88.4% | 97.4% | 94.1% | 0.17 |
| | GSM8K test | 0.0% | 3.4% | 4.7% | 2.23 |
| | SVAMP | 1.0% | 13.0% | 12.7% | 1.31 |
| | ASDiv | 3.8% | 14.8% | 15.6% | 1.62 |
| Qwen2.5-1.5B-Instruct (Part A baseline) | GSM8K train | 40.8% | 75.6% | 60.2% | 0.29 |
| | GSM8K validation (ours) | 39.8% | 74.6% | 61.4% | 0.29 |
| | GSM8K test | 0.0% | 4.0% | 5.1% | 2.25 |
| | SVAMP / ASDiv | 1.3% / 0.8% | 10.0% / 9.8% | 10.8% / 11.7% | 1.50 / 1.75 |
| GRPO seed 1 (Part B) | GSM8K train | 83.0% | 96.8% | 90.8% | 0.17 |
| | GSM8K validation (ours) | 80.8% | 95.8% | 89.8% | 0.17 |
| | GSM8K test | 0.0% | 3.2% | 4.6% | 2.48 |
| SFT seed 1 (Part B) | GSM8K train | 87.4% | 97.8% | 93.7% | 0.16 |
| | GSM8K validation (ours) | 85.8% | 97.4% | 93.0% | 0.17 |
| | GSM8K test | 0.0% | 3.4% | 4.6% | 2.33 |

Checked that this is the model as downloaded: `models/Qwen2.5-1.5B/model.safetensors` was last written at download time (Nov 26, 16:10) and no training script writes to that folder.

- **The untuned base model completes 89% of GSM8K train questions word for word and 0% of GSM8K test questions.** The GSM8K train split was evidently in Qwen2.5's pretraining data. The instruct model shows the same pattern, weaker (41%).
- **Our validation split is part of the official train split, so it is memorized too (88.4%).** This fits the base model's 13-point gap between validation (76.7) and test (63.4). Validation scores are therefore not a measure of generalisation. They were only used to choose settings; every reported comparison is on the test sets, where exact reproduction is 0% (GSM8K test), 1.0% (SVAMP) and 3.8% (ASDiv).
- **This is a likely reason SFT does not help.** SFT trains on questions the model has already absorbed in pretraining, so it adds little new information and mainly changes the answer style (entry 22). DPO and GRPO instead learn from the model's own attempts scored for correctness, a signal the pretraining did not contain. This is an interpretation; the probe shows the exposure, not the cause.
- SFT leaves the picture unchanged (87.4% on train, loss 0.16 before and after): two more epochs on these questions do not make them more familiar than they already were.
- GRPO does not increase memorization (83.0% against 89.0% on train) and its gains appear on the unmemorized test sets, so they are not recall.
- Not yet checked: whether the base model has also memorized the reference solutions, not only the questions.

**Consequence for the report:** state plainly that GSM8K train is contaminated for this model family, that validation was used only for selection, and that all claims rest on GSM8K test, SVAMP and ASDiv.
**Files:** `study/memorization/<model>/summary.json` and per-question `.jsonl`.

---
## 24. Part B human audit sample drawn (Nov 27, evening)

`python -m src.build_audit --systems b_base b_sft_s1 b_dpo_s1 b_grpo_s1 --correct 17,17,16 --wrong 9,8,8 --audit_only --out study/audit_b --seed 2027`

- 300 items: per system (base and seed 1 of SFT, DPO, GRPO) 50 answers with the right final number (17 GSM8K, 17 SVAMP, 16 ASDiv) and 25 with the wrong one (9, 8, 8). This meets the professor's floor of 50 correct answers per method.
- Same page, rubric (0/1/2) and grader rotation as Part A; each item goes to two graders and the third settles disagreements. The page does not name the system; the mapping is only in `study/audit_b/key.json`, which is not in git.
- Limitation: blinding is imperfect, because the SFT model always ends with `#### n` and its answers are short, so a grader can often guess which answers are SFT.
- Grading has not started.

**Files:** `study/audit_b/audit_page.html` (open locally), `study/audit_b/key.json` (lab machine only).

---
## 25. LLM judge: Muse Ember chosen, audit sets graded, full run started (Nov 27, night)

Decision (user): the judge is a Meta Muse model. Muse Ember (`muse-ember-1.0`) is used for both validation and the full run, because Muse Wonder would cost about 40 times more at scale. The prompt (`src/judge_prompt.md`) is unchanged from the frozen version tuned on the 40 calibration items.

- **Ember against Wonder on the 40 calibration items:** same score on 35 of 40 (87.5%). All 5 differences are Ember one step stricter (2 to 1 three times, 1 to 0 twice).
- **Audit sets graded by Ember:** Part A (400 items, $0.35) and Part B (300 items, $0.28). No failed or malformed replies.
- **Part B audit sample, judge grades only (human grades still to come):**

| System | Right answer: score 2 / 1 / 0 (of 50) | Wrong answer: score 2 / 1 / 0 (of 25) |
|---|---|---|
| Base | 48 / 2 / 0 | 1 / 3 / 21 |
| SFT s1 | 47 / 3 / 0 | 0 / 3 / 22 |
| DPO s1 | 49 / 1 / 0 | 1 / 4 / 20 |
| GRPO s1 | 49 / 1 / 0 | 1 / 4 / 20 |

  Right answers with flawed reasoning are rare for every system (1 to 3 of 50); with 50 items the systems cannot be told apart on this. Among wrong answers the most common first error is "wrong operation or setup" for all four systems (11 to 16 of 25), then "misread question".
- **Full run started:** Ember on all 3,793 test questions for base and seed 1 of SFT, DPO, GRPO (15,172 answers), about $0.94 per 1,000 answers, so about $14 (the plan estimated $8).
- The judge is not yet validated against human grades: that needs the settled Part A grades (139 of 400 graded so far) and the Part B grades.

**Files:** `study/judge/muse-ember-1.0/{calib,audit,audit_b}/results.jsonl`; full runs in `study/judge/muse-ember-1.0/full_<system>/`. `src/judge_meta.py` now takes `--audit_dir audit_b`.

---
## 26. Sampled decoding, all three seeds (Nov 27, 17:30 to 22:28, lab GPU)

Same setup as entry 21 (8 answers per question, temperature 1.0). Mean over seeds 1 to 3, with the three seed values in brackets. Base is a single model.

| System | GSM8K sampled | GSM8K vote | GSM8K any | SVAMP sampled | SVAMP vote | SVAMP any |
|---|---|---|---|---|---|---|
| Base | 37.2 | 62.5 | 81.5 | 53.6 | 76.3 | 90.7 |
| SFT | 35.6 (35.5, 35.6, 35.7) | 59.1 (58.7, 58.8, 59.9) | 78.2 | 51.2 (51.3, 52.5, 49.8) | 72.9 (74.3, 73.7, 70.7) | 88.9 |
| DPO | 60.0 (57.4, 63.1, 59.6) | 76.6 (75.3, 78.2, 76.3) | 90.4 | 66.6 (62.3, 70.6, 67.0) | 80.3 (76.7, 83.0, 81.3) | 92.8 |
| GRPO | 74.6 (74.1, 74.5, 75.2) | 82.8 (82.3, 82.4, 83.7) | 92.4 | 81.3 (81.5, 82.5, 79.8) | 87.5 (87.0, 87.3, 88.3) | 94.8 |

- The seed-1 picture in entry 21 holds for all seeds: SFT ≈ base < DPO < GRPO under every decoding rule, on both sets.
- Reliability of a single sampled answer on GSM8K: base 37.2, SFT 35.6, DPO 60.0, GRPO 74.6.
- Under majority voting DPO is above the base model on SVAMP for every seed (76.7, 83.0, 81.3 against 76.3), although under greedy decoding it averaged 2.9 points below. DPO's greedy answers are its weak point, not what it has learned.
- Voting adds 6.7 points to DPO on GSM8K (69.9 greedy to 76.6) and 5.0 to GRPO (77.8 to 82.8); it does not help the base model or SFT.

**Files:** `study/eval_sampled/<model>/summary.json`.

---
## 27. LLM judge, full run on the Part B test sets (Nov 27, 21:15 to 22:45)

Muse Ember graded every test answer of base and seed 1 of SFT, DPO and GRPO: 15,172 answers, none malformed, $13.11 (base $3.45, SFT $2.85, DPO $3.88, GRPO $2.93). Scores: 2 = reasoning fully valid, 1 = right approach with a local flaw, 0 = invalid. The judge is not yet validated against human grades, so treat these as provisional.

**Share of all answers with fully valid reasoning (score 2):**

| System | GSM8K | SVAMP | ASDiv |
|---|---|---|---|
| Base | 64.2 | 72.0 | 82.1 |
| SFT s1 | 57.7 | 61.0 | 78.1 |
| DPO s1 | 63.7 | 66.0 | 79.0 |
| GRPO s1 | 75.7 | 76.3 | 88.0 |

**Among answers with the right final number, share whose reasoning is flawed (score 1 or 0):**

| System | GSM8K | SVAMP | ASDiv |
|---|---|---|---|
| Base | 3.7 (of 836) | 6.7 (of 224) | 3.3 (of 1,722) |
| SFT s1 | 6.3 (of 808) | 6.6 (of 196) | 3.2 (of 1,725) |
| DPO s1 | 6.8 (of 888) | 7.9 (of 214) | 4.7 (of 1,725) |
| GRPO s1 | 3.3 (of 1,030) | 6.1 (of 244) | 2.7 (of 1,928) |

- **GRPO's extra right answers come with valid reasoning.** Its share of valid-reasoning answers rises with its solve rate (GSM8K 64.2 to 75.7), and its rate of right answers with flawed reasoning is the lowest of the four on every set. It did not learn to reach the number by shortcuts.
- **DPO's gain is less clean.** DPO seed 1 solves more GSM8K questions than base (67.3 against 63.4) but its share of valid-reasoning answers is no higher (63.7 against 64.2), because right answers with a flaw nearly double (6.8 against 3.7).
- **SFT** has the lowest valid-reasoning share on every set, and on GSM8K its right answers are flawed about as often as DPO's (6.3).
- For all four systems the most common first error in wrong answers is "wrong operation or setup", then "misread question"; arithmetic errors are a small share.
- **ASDiv caveat:** the judge gives score 2 to 26.5% of the base model's wrong ASDiv answers (15.4% for GRPO, 16.5% for DPO, 6.5% for SFT), against 9% or less on GSM8K and SVAMP. That points to ASDiv gold answers or our answer reader marking some valid answers wrong (for example answers with units, ratios or several parts). It needs a manual look before ASDiv numbers are interpreted closely; it affects all systems, not the ranking.

**Reproduce:** `python -m src.judge_summary_b`.
**Files:** `study/judge/muse-ember-1.0/full_<system>/results.jsonl`.
**Meta API spend:** about $13.8 in total for the judge (calibration, both audit sets and the full run).

---
## 28. Follow-up started: SFT and DPO on the base model's own sampled answers (Nov 27, 23:20)

Request (user): give DPO the same sampled answers GRPO works from, and try to improve SFT and DPO; check on validation first and only then run seeds. The first Part B results are kept unchanged; the new models are named `b2_*`.

**Reading of "same pairs as GRPO":** GRPO's answers are generated during training and were not saved, so they cannot be reused literally. What is matched is the budget: GRPO sees 8 sampled answers for each of the 6,725 training questions in its one epoch; the 8 base-model answers per question sampled for DPO (`dpo_samples.jsonl`, 53,800 answers, 48.2% correct) are the same count. The first DPO run used only 2 pairs per question (10,014 pairs); the new pair set uses every distinct answer.

**Data (`python -m src.build_selfgen_data`, no new sampling):**
- `sft_correct.jsonl`: 25,924 distinct correct answers over 6,062 questions.
- `dpo_pairs_all.jsonl`: 32,218 (correct, wrong) pairs over 5,718 questions, every distinct answer used at least once.
- Read 6 random rows: answers end cleanly at the final answer, none is cut off (longest 2,807 characters); only 2.8% use the `#### n` line, the rest end with "The answer is n" or similar.

**Variants, seed 1, scored on validation first:**

| Name | Change | Updates | Support in the literature |
|---|---|---|---|
| `sft_rft` (1e-5 and 5e-6, 1 epoch) | SFT on the model's own correct answers instead of the GSM8K reference solutions | 406 | Rejection-sampling fine-tuning, Yuan et al. 2023 (arXiv:2308.01825): 35.9 to 49.3 on GSM8K for LLaMA-7B over plain SFT |
| `dpo_nll` | First-run pairs and 2 epochs, plus a log-likelihood term on the chosen answer (weight 1.0) | 314 | Iterative Reasoning Preference Optimization, Pang et al. 2024 (arXiv:2404.19733): the added term was reported as crucial; plain DPO on first-round pairs was no better than SFT there |
| `dpo_all` | All 32,218 pairs, 1 epoch | 504 | more distinct reasoning paths (same two papers) |
| `dpo_all_nll` | Both | 504 | |

**Gate:** seeds 2 and 3 and test-set scoring only run for a method if its best variant beats that method's first-run seed-1 validation score (SFT 76.5, DPO 80.2). Validation is the memorized split (entry 23), so it is used for selection only.
**Caveat for the report:** SFT on self-generated correct answers uses the correctness check, so it is no longer "learning from reference solutions". Both SFT results must be shown, labelled by what they train on.
**Code:** `src/run_study_b2.py`; `src/train_sft.py --data`, `src/train_dpo.py --sft_weight`.

---
## 29. Follow-up pilots on validation (Nov 27, 23:26 to Nov 28, 04:51)

Seed 1, greedy validation, penalty off. Reference: base 76.7, first-run SFT 76.5, first-run DPO 80.2, GRPO 88.0.

| Variant | Updates | Validation | Mean tokens | Note |
|---|---|---|---|---|
| SFT on own correct answers, 5e-6, 1 epoch | 406 | 76.7 | 185 | |
| SFT on own correct answers, 1e-5, 1 epoch | 406 | 76.6 | 189 | |
| SFT on own correct answers, 2e-5, 1 epoch | 406 | 77.3 | | added after the first two were flat |
| SFT on own correct answers, 1e-5, 3 epochs | 1,216 | **79.6** | | added; chosen |
| SFT on own correct answers, 2e-5, 3 epochs | 1,216 | 79.4 | | added; no further gain |
| DPO + likelihood term, first-run pairs, 2 epochs | 314 | 79.3 | 178 | |
| DPO, all 32,218 pairs, 1 epoch | 504 | 74.2 | 257 | 10.3% of answers reach the 1,024-token cap |
| DPO + likelihood term, all pairs, 1 epoch | 504 | **81.6** | 179 | chosen; 0.9% reach the cap |

- **SFT:** on the model's own correct answers, more training helps (76.6 at 1 epoch, 79.6 at 3), the opposite of SFT on reference solutions, where more training lowered the score (entry 17). It levels off at 3 epochs.
- **DPO, all pairs, plain loss:** worse than the base model. The training loss ended lower than in the first run (0.26 against 0.29) while answers grew longer and one in ten never finished, the same over-push seen at learning rate 2e-5 (entry 18). So DPO's distance from GRPO is not due to seeing fewer of the sampled answers.
- **DPO, all pairs, with the likelihood term:** 81.6, the best DPO result so far, with answers back to normal length. The term alone on the small pair set did not help (79.3); it matters when the preference signal is strong enough to distort the answers. This matches Pang et al. 2024, who report the term as necessary.
- The extra SFT variants were added after seeing the first pilots; all choices were made on validation only.

**Decision:** both methods pass the gate. Three seeds each of `b2_sft` (own correct answers, 1e-5, 3 epochs) and `b2_dpo` (all pairs + likelihood term, 1e-5, 1 epoch), then test-set scoring.
**Files:** `study/b2_pilots.json`, `study/eval/b2_pilot/`.

---
## 30. Follow-up result: three seeds on the test sets (Nov 28, 04:51 to 11:47)

Greedy, penalty off. Mean ± standard deviation over seeds 1 to 3, seed values in brackets. `b2_sft`: SFT on the base model's own correct answers, 1e-5, 3 epochs. `b2_dpo`: DPO on all 32,218 pairs with the likelihood term, 1e-5, 1 epoch.

| System | GSM8K test | SVAMP | ASDiv |
|---|---|---|---|
| Base, untuned | 63.4 | 74.7 | 79.2 |
| SFT, reference solutions (first run) | 61.0 ± 0.5 | 66.0 ± 0.6 | 79.6 ± 0.3 |
| SFT, own correct answers (follow-up) | 65.8 ± 0.7 (66.4, 66.0, 65.0) | 77.1 ± 1.1 (76.3, 78.3, 76.7) | 80.7 ± 0.4 (80.5, 80.4, 81.1) |
| DPO, 2 pairs per question (first run) | 69.9 ± 2.7 | 71.8 ± 3.0 | 80.6 ± 1.1 |
| DPO, all pairs + likelihood term (follow-up) | 68.5 ± 0.5 (69.1, 68.4, 68.1) | 72.1 ± 3.4 (70.3, 76.0, 70.0) | 81.6 ± 0.4 (81.4, 81.3, 82.1) |
| GRPO | 77.8 ± 1.0 | 81.6 ± 1.7 | 88.0 ± 0.8 |

**Exact McNemar tests, p for seeds 1 / 2 / 3:**

| Comparison | GSM8K | SVAMP | ASDiv |
|---|---|---|---|
| Follow-up SFT against base | 0.0027 / 0.0091 / 0.11 (higher) | 0.44 / 0.043 / 0.33 (higher) | 0.030 / 0.048 / 0.0016 (higher) |
| Follow-up SFT against first-run SFT, same seed | 0.0004 / 0.001 / 0.002 (higher) | 0.0001 / 0.00003 / 0.0005 (higher) | 0.21 / 0.43 / 0.17 |
| Follow-up DPO against base | 0.00004 / 0.0003 / 0.0008 (higher) | 0.10 / 0.65 / 0.098 | 0.010 / 0.015 / 0.0007 (higher) |
| Follow-up DPO against first-run DPO, same seed | 0.16 / 0.0008 (lower) / 0.23 | 0.78 / 0.78 / 0.78 | 0.013 (higher) / 0.82 / 0.37 |

- **SFT now improves on the base model on all three test sets**, by 2.4, 2.4 and 1.5 points. Significant for two of three seeds on GSM8K, all three on ASDiv, one of three on SVAMP. Against the first SFT run it is significantly better on GSM8K and SVAMP for every seed; the SVAMP loss of the first run is gone.
- **DPO is not improved by the follow-up.** The means are within one point of the first run on every set (68.5 against 69.9, 72.1 against 71.8, 81.6 against 80.6). What changes is the spread on GSM8K (0.5 against 2.7). The validation gain (81.6 against 80.2) did not carry to the test sets, which is expected given that validation is memorized (entry 23).
- **DPO's SVAMP score still varies by seed** (70.0 to 76.0) and is not significantly different from base for any seed, in either run.
- **GRPO remains well ahead of every SFT and DPO variant** on all three sets (GSM8K: 77.8 against 69.9 at best).
- Given the same 8 base-model answers per question that GRPO's budget corresponds to, neither SFT nor DPO comes close to GRPO. The remaining difference between DPO and GRPO is therefore not the number of sampled answers; the candidates are that GRPO samples from the current model at every update (the DPO pairs all come from the untuned model) and that it uses a different objective. An iterated DPO (resample from the DPO model, train again) would test the first.

**Report wording:** two SFT rows, labelled by what they train on; the follow-up SFT uses the correctness check and so is no longer supervised by reference solutions. For DPO, report the first run as the main result and the follow-up as a robustness check.
**Figure:** `docs/figures/part_b_followup.png`. **Statistics:** `python -m src.stats_b` (now includes the `b2_*` models and the follow-up against first-run tests).
**Files:** `study/eval/b2_{sft,dpo}_s{1,2,3}/summary.json`, checkpoints in `study/ckpt/b2_*`.

---
## 31. Reporting judge changed to Claude Haiku 5.5 (Nov 28, 12:00 to 12:36)

Decision (user): every LLM-judge number shown in the report or slides comes from a Claude model. Judge: `claude-haiku-5-5` (as in the proposal), same frozen prompt and 0/1/2 rubric, effort "medium", Message Batches API. The Muse Ember grades (entries 25 and 27) are kept only as a second, independent judge for an agreement check; **the tables below replace the ones in entries 25 and 27 for reporting.**

Graded: 40 calibration items, 400 Part A audit items, 300 Part B audit items, and all 15,172 test answers of base and seed 1 of SFT, DPO, GRPO. 15,912 answers, none failed or malformed. Cost by the script's price table: $2.82 (not checked against the account's billing page). An outdated `ANTHROPIC_WORKSPACE_ID` in the machine's environment had to be unset for the calls to work.

**Share of all answers with fully valid reasoning (score 2), Claude Haiku 5.5:**

| System | GSM8K | SVAMP | ASDiv |
|---|---|---|---|
| Base | 64.5 | 72.0 | 81.6 |
| SFT s1 (reference solutions) | 57.5 | 60.7 | 76.6 |
| DPO s1 | 63.9 | 66.0 | 78.8 |
| GRPO s1 | 75.5 | 75.0 | 87.2 |

**Among answers with the right final number, share with flawed reasoning (score 1 or 0):**

| System | GSM8K | SVAMP | ASDiv |
|---|---|---|---|
| Base | 3.5 (of 836) | 6.7 (of 224) | 3.6 (of 1,722) |
| SFT s1 | 6.9 (of 808) | 7.1 (of 196) | 4.9 (of 1,725) |
| DPO s1 | 6.3 (of 888) | 8.9 (of 214) | 4.8 (of 1,725) |
| GRPO s1 | 3.5 (of 1,030) | 7.8 (of 244) | 3.6 (of 1,928) |

**Part B audit sample (300 items), Claude grades, score 2 / 1 / 0:** right answers (of 50): base 47/3/0, SFT 48/2/0, DPO 48/2/0, GRPO 48/2/0. Wrong answers (of 25): base 1/2/22, SFT 1/3/21, DPO 1/3/21, GRPO 1/3/21.

- The conclusions of entry 27 hold under the Claude judge: GRPO has the most valid-reasoning answers on every set and its right answers are flawed no more often than the base model's on GSM8K and ASDiv; DPO seed 1 solves more GSM8K questions than base but has no more valid-reasoning answers (63.9 against 64.5); SFT on reference solutions is lowest on every set.
- One difference from Ember: on SVAMP, Claude rates GRPO's right answers as flawed slightly more often than the base model's (7.8 against 6.7, 19 against 15 answers); with 244 and 224 answers this is not a reliable difference.
- First error in wrong answers: "wrong operation or setup" first, "misread question" second, for all systems.
- ASDiv caveat unchanged: Claude also gives score 2 to 25.0% of the base model's wrong ASDiv answers (15.0% GRPO, 16.0% DPO, 5.3% SFT). Two independent judges agreeing on this strengthens the suspicion that some ASDiv answers are marked wrong when they are right.

**Agreement between the two judges on the same answers (`python -m src.judge_agreement`):**

| Set | n | Same score | Cohen's kappa | Quadratic-weighted kappa |
|---|---|---|---|---|
| Calibration | 40 | 87.5% | 0.78 | 0.93 |
| Part A audit | 400 | 96.8% | 0.92 | 0.96 |
| Part B audit | 300 | 97.3% | 0.95 | 0.98 |
| Full test sets, 4 systems | 15,172 | 96.1% | 0.90 | 0.96 |

Only 33 of 15,172 answers get opposite scores (0 against 2). Agreement between two LLM judges is not validation against people: that still needs the human grades.
**Not yet judged:** the follow-up models (`b2_sft`, `b2_dpo`).
**Reproduce:** `python -m src.judge_summary_b claude-haiku-5-5` (or `muse-ember-1.0`).
**Files:** `study/judge/claude-haiku-5-5/{calib,audit,audit_b,full_<system>}/results.jsonl`.

---
## 32. Human validation: status, first judge-against-human figures, Part B grading page (Nov 28)

**Part A audit (400 items, instruct-model answers), read from the grading page's database on Nov 28:**

| Grader | First grades done | Assigned | Left |
|---|---|---|---|
| Sai | 101 | 267 | 166 |
| Ashrith | 124 | 267 | 143 |
| Chandra | 116 | 266 | 150 |

- 140 of 400 items have both grades. The two graders gave the same score on 133 (95.0%, Cohen's kappa 0.87). All 7 disagreements have been settled by the third grader. Consensus scores: 109 items at 2, 15 at 1, 16 at 0.
- **Judge against the human consensus on those 140 items:**

| Judge | Same score as the human consensus | Cohen's kappa |
|---|---|---|
| Claude Haiku 5.5 (reporting judge) | 92.9% (130 of 140) | 0.81 |
| Muse Ember | 92.9% (130 of 140) | 0.81 |
| For comparison: human against human | 95.0% | 0.87 |

  Claude's 10 differences: 6 items the humans scored 1 and Claude scored 0, 2 scored 2 by humans and 1 by Claude, 1 scored 0 against 1, 1 scored 1 against 2. So the judge is slightly stricter than the graders on the middle score, and never disagrees by two steps.
- These 140 items are answers from the Part A (instruct) models. The judge has not yet been checked against people on Part B answers.

**Part B audit (300 items):** grading page published as "Team 11 Reasoning Audit B" at https://claude.ai/artifact/DvrQgx9ph4fXFn7FqxmXM5 (private until shared with the two teammates from the Share menu). Same sample as entry 24 (key file unchanged). Each grader has 200 first grades; the third grader settles disagreements (about 5% so far in Part A, so roughly 15 items in total). No grades entered yet.

**What is still needed from people:**
1. Part B: 200 first grades each, then settle disagreements. This is the required part: it validates the judge on the models the report is about and gives the human rate of right answers with flawed reasoning (50 right answers per system).
2. Part A: 166 / 143 / 150 first grades left. The plan allowed freezing Part A at the graded items; 140 consensus items already give a judge-against-human figure.

---
## 33. Claude Haiku judge on the follow-up models (Nov 28)

The two follow-up models (seed 1 each) were scored by the reporting judge, Claude Haiku 5.5, on all 3,793 test answers each
(batches msgbatch_01NfoZ1ummKezDmZvRTAWBAC and msgbatch_017rm6xs92VTM6NZmm38koVH; 0 malformed; about $0.74 each by the script's price table).
`src/judge_summary_b.py` now includes them.

Share of answers with fully valid reasoning (score 2), seed 1, GSM8K test / SVAMP / ASDiv:

| System | GSM8K | SVAMP | ASDiv |
|---|---|---|---|
| Base | 64.5 | 72.0 | 81.6 |
| SFT, reference solutions | 57.5 | 60.7 | 76.6 |
| SFT, own correct answers (follow-up) | 67.3 | 73.3 | 82.0 |
| DPO, first run | 63.9 | 66.0 | 78.8 |
| DPO, all pairs + NLL (follow-up) | 66.3 | 66.7 | 81.3 |
| GRPO | 75.5 | 75.0 | 87.2 |

Right answer with flawed reasoning (score 0 or 1 among exact-match-correct answers), same order of test sets:
follow-up SFT 4.6 / 8.3 / 4.8; follow-up DPO 5.8 / 7.1 / 5.2 (base 3.5 / 6.7 / 3.6; GRPO 3.5 / 7.8 / 3.6).

Reading:
- Follow-up SFT is the only SFT variant whose reasoning quality is at or above base on all three sets (+2.8 / +1.3 / +0.4 points), and it is about 10 points above SFT on reference solutions on GSM8K and 12.6 on SVAMP. This agrees with the exact-match result (entry 30).
- Follow-up DPO is above first-run DPO on all three (+2.4 / +0.7 / +2.5) but still below base on SVAMP (66.7 vs 72.0).
- GRPO remains the best on every set by 8 points or more on GSM8K.
- These are single-seed judge numbers; no significance test was run on judge scores.

---
## 34. Presentation deck; judge against humans as precision, recall and F1 (Nov 29)

**Deck:** 11 slides, target 12.5 minutes, at https://claude.ai/artifact/Hh6fYdi3yCTusbZv2ixh1M (private until shared; downloads as PowerPoint or PDF). Title is the proposal title. Speaker notes carry the script, the owner of each slide and a time budget (Ashrith 1, 2, 7, 10; Chandra 3, 8, 9; Sai 4-6, 11; about 3.5 to 4 minutes each).

**Judge against the human consensus as per-class metrics** (the professor asks for precision, recall and F1, not overall agreement). Computed on Nov 29 from the grading page's database (grades and adjudications) joined to `study/judge/claude-haiku-5-5/audit/results.jsonl`, 140 Part A consensus items; rows are the human grade, columns the Claude Haiku grade:

| Human consensus | Judge 0 | Judge 1 | Judge 2 | n |
|---|---|---|---|---|
| 0, invalid | 15 | 1 | 0 | 16 |
| 1, partly correct | 6 | 8 | 1 | 15 |
| 2, fully valid | 0 | 2 | 107 | 109 |

| Class | Precision | Recall | F1 |
|---|---|---|---|
| Invalid | 71.4 | 93.8 | 81.1 |
| Partly correct | 72.7 | 53.3 | 61.5 |
| Fully valid | 99.1 | 98.2 | 98.6 |
| Macro average | 81.1 | 81.7 | 80.4 |

- The judge is reliable on the class the results use (fully valid) and weakest on the middle class, where it is stricter than the graders.
- Still Part A answers only. The Part B grades (200 each) are not entered, so the deck does not claim the judge was validated on Part B.

**Not on the slides:** the arithmetic checker (results exist only for Part A under the old decoding, `study/report/results.json`), the Muse Ember judge, validation scores, sampled-decoding tables other than one DPO figure.

---
## 35. Part B human grading complete; three problems it exposed (Nov 30)

Read from the Part B grading page's database on Nov 30: 600 first grades (300 items x 2 graders), 5 adjudications.

**Agreement.** Two graders gave the same score on 264 of 300 items (88.0%, Cohen's kappa 0.77; Part A was 95.0%, 0.87). 36 disagreements: 20 are 0 against 1, 14 are 1 against 2, 2 are 0 against 2. Only 5 are settled; **31 are still open** (A015, A018, A021, A024, A026, A033, A044, A047, A050, A055, A057, A062, A065, A074, A089, A104, A107, A113, A122, A130, A143, A159, A171, A176, A185, A203, A224, A270, A285, A297, A300).

**Judge (Claude Haiku 5.5) against the human consensus, 269 resolved items** (rows human, columns judge 0/1/2): [48, 0, 2], [19, 10, 5], [0, 10, 175]. Same score 86.6%, kappa 0.72, macro F1 71.5. Per class precision / recall / F1: invalid 71.6 / 96.0 / 82.1; partly correct 50.0 / 29.4 / 37.0; fully valid 96.2 / 94.6 / 95.4. As in Part A the judge is reliable on "fully valid" and stricter than people on the middle class.

**Right answers with flawed reasoning, human consensus (of 50 per system, resolved items only):** base 1 of 42 (8 open), SFT 0 of 50, DPO 4 of 46 (4 open), GRPO 0 of 50.

**Problem 1: a leftover prompt line at the end of base and DPO answers.** Many answers end, after the solution, with the sentence "You are an AI assistant that helps people find information. ..." (text the base model memorised in pretraining). Share of test answers containing it (GSM8K / SVAMP / ASDiv): base 14.0 / 20.3 / 21.3; DPO s1 23.2 / 31.3 / 26.4 (s3 reaches 39.6 on ASDiv); SFT and GRPO 0.0. It contains no number, so it does not change the exact-match score, and the judge does not penalise it (DPO right answers rated flawed: 4.8% with the line, 6.8% without). The human graders did penalise it, inconsistently (some scored 1 "other: irrelevant statement", some 2 with a note), which explains much of the lower agreement and most of the base and DPO "flawed" right answers above. A grading rule is needed before the 31 open items are settled.

**Problem 2: the answer reader takes the last number, which is sometimes not the answer.** Example (A127, DPO, ASDiv): the answer ends "The car dealer sold a total of 57 cars in 3 days", gold 57, read as 3, marked wrong. Count of wrong-marked answers whose final line contains the gold number (an upper bound on such misses, not verified one by one), and the solve rate if all were counted right:

| System (seed 1) | GSM8K | SVAMP | ASDiv |
|---|---|---|---|
| Base | 47 (63.4 to 66.9) | 10 (74.7 to 78.0) | 100 (79.2 to 83.8) |
| SFT | 2 (61.3 to 61.4) | 0 | 4 (79.3 to 79.5) |
| DPO | 25 (67.3 to 69.2) | 3 (71.3 to 72.3) | 78 (79.3 to 82.9) |
| GRPO | 0 (78.1) | 2 (81.3 to 82.0) | 8 (88.7 to 89.1) |

So the base and DPO scores are understated by up to about 2 to 5 points and the GRPO and SFT scores are not, because SFT ends with `#### n` and GRPO was rewarded through this same reader and learned to end on the answer. On this bound the GRPO gain over base would be about 11 / 4 / 5 points instead of 14.4 / 6.9 / 8.8. The order of the methods does not change. The judge's valid-reasoning shares, which do not depend on the reader, give gains of 11.0 / 3.0 / 5.6, consistent with the bound. This also explains the ASDiv caveat in entries 27 and 31. Not yet decided: whether to re-score everything with a corrected reader and report both.

**Problem 3: faulty test questions.** Graders flagged about 13 of the 100 sampled wrong answers as a wrong gold answer or an unanswerable question, nearly all in SVAMP and ASDiv (for example ASDiv-1908: gold 34 where the question asks for the 64 minutes saved; ASDiv-1483: "how long are the pieces", two answers, gold lists one; SVAMP-113: picks 172 potatoes from 77). These hit every system and are noise in the wrong-answer sample.

**Decisions needed (team lead):** the grading rule for the leftover line; settling the 31 open items; whether to re-score with a corrected reader.

## 36. Presentation direction from the team lead, and the Nov 30 class feedback (Nov 30)

**Decisions (user):**
- The deck presents the base-model study only. The earlier instruct-model run is not part of the story; it moves to one hidden backup slide after the closing slide.
- Slides are to be rebuilt with larger type and one message per slide; the current 11-slide deck is too crowded. No slide changes until the open decisions below are settled.
- The opening is to set up the task, the datasets and where our methods sit in post-training (RLHF against RLVR), built up step by step as the speaker talks.
- Add training time, compute cost and inference time for each method.

**Professor's remarks to four teams on Nov 30** (recording transcribed automatically, paraphrased): asked for time per sample and cost at larger scale; told a team to state openly that its labels are noisy; said validation scores must never be shown, only test results; rejected a team's guessed cause for an error and required the stated cause to be defensible; said not to mention the tokenizer; pressed a presenter who could not explain their own architecture diagram. Combined with the Nov 18 and Nov 23 remarks in a notes page: https://claude.ai/artifact/AoZHEv3JYUdazTnCeu5ojV (private until shared).

**Facts gathered for the cost question:** mean answer length in tokens on GSM8K test / SVAMP / ASDiv (seed 1): base 188.4 / 129.8 / 137.9; SFT 99.5 / 47.6 / 56.3; DPO 233.0 / 176.7 / 173.0; GRPO 183.7 / 121.3 / 131.1. GRPO training 75.5 minutes on a Modal H100 (about $5 per run). SFT and DPO base-model training times still to be collected from the run logs; they ran on the lab GPU, so times are not directly comparable.

**Open decisions:** headline numbers (original answer reader, corrected, or both); grading rule for the leftover assistant line; whether the proposal names the instruct or the base model; RLHF/RLVR wording for DPO; presenting medium; slide count and speaker split.

## 37. Corrected answer reader, final Part B human grades, and training cost (Nov 30, night)

**Decision (user):** correct the answer reader, re-score every model, and report the corrected scores. The leftover "You are an AI assistant..." line was graded 2 (not a reasoning flaw) by all three graders; the team lead will say this upfront.

**Corrected reader (`extract_answer_v2` in `src/common.py`, script `src/rescore_v2.py`).** Unchanged when the answer has `####` or a boxed number. Otherwise, if a line states the answer with a keyword ("Final answer:", "The answer is", "Answer:"), it takes the first number after the keyword on that line instead of the last number in the text. The rule was chosen on GSM8K validation only (base model: 18 answers gained, 5 lost; examples such as "Final answer: James delivers 1000 bags in 5 days."). It is still imperfect: a sentence such as "The load of 12 crates ... will weigh 96 kilograms" is now read as 12. Training rewards and DPO pair labels used the original reader and are not changed. The script reproduces every stored score exactly with the original reader.

Test sets, exact-match solve rate (%), mean of 3 seeds where there are seeds. Original reader in brackets.

| System | GSM8K test | SVAMP | ASDiv |
|---|---|---|---|
| Base | 64.8 (63.4) | 76.3 (74.7) | 81.5 (79.2) |
| SFT, reference solutions | 61.0 (61.0) | 66.0 (66.0) | 79.6 (79.6) |
| DPO | 70.2 (69.9) | 72.1 (71.8) | 81.2 (80.6) |
| GRPO | 77.8 (77.8) | 81.3 (81.6) | 88.2 (88.0) |
| GRPO, random reward (1 seed) | 67.8 (65.6) | 73.0 (74.7) | 82.9 (80.9) |
| SFT on own correct answers | 67.9 (65.8) | 78.3 (77.1) | 82.8 (80.7) |
| DPO follow-up | 69.2 (68.5) | 72.4 (72.1) | 83.0 (81.6) |

Gain over base with the corrected reader (GSM8K / SVAMP / ASDiv): GRPO +13.0 / +5.0 / +6.7; DPO +5.4 / -4.2 / -0.3; SFT -3.8 / -10.3 / -1.9; random-reward GRPO +3.0 / -3.3 / +1.4; SFT on own answers +3.1 / +2.0 / +1.3.

- The correction is smaller than the upper bound in entry 35 (base +1.4 / +1.6 / +2.3, not +3.5 / +3.3 / +4.6), because that bound counted any answer whose last line contains the gold number.
- The order of the methods is unchanged. DPO now gains on GSM8K only and is below base on SVAMP.
- The random-reward control is 3.0 points above base on GSM8K (one seed) and below it on SVAMP, so about 10 of GRPO's 13 points on GSM8K are attributable to the correctness reward.
- Significance tests (McNemar) have not been re-run with the corrected reader.
- Files: `study/report/rescore_v2_val.json`, `study/report/rescore_v2_test.json`.

**Part B human grading, final.** All 36 disagreements are now adjudicated (300 items with a consensus). Two graders: same score on 264 of 300 (88.0%), kappa 0.77. Claude judge against consensus (rows human 0/1/2, columns judge): [55,0,2], [28,10,6], [2,10,187]; 84.0% same, kappa 0.68, macro precision / recall / F1 70.2 / 71.1 / 67.9. Per class precision / recall / F1: invalid 64.7 / 96.5 / 77.5; partly correct 50.0 / 22.7 / 31.2; fully valid 95.9 / 94.0 / 94.9. Right answers with flawed reasoning by consensus: base 1 of 50, SFT 0 of 50, DPO 4 of 50, GRPO 0 of 50. These replace the provisional figures in entry 35.

**Training cost, base-model runs** (from each run's `train_stats.json`; mean of 3 seeds): SFT 5.5 minutes, 13.6 GB peak, lab GPU; DPO 35.7 minutes, 31.1 GB, lab GPU, plus sampling the answers for 10,014 pairs beforehand; GRPO 57.7 and 50.6 minutes for seeds 2 and 3 (seed 1 not recorded; mean 54), rented H100, about $4 per run; the 75.5 minutes and 59 GB peak quoted earlier are from the learning-rate 1e-6 pilot. SFT on own correct answers 44.2 minutes. The GPUs differ, so times are indicative only.

**Proposal check:** the approved proposal names Qwen2.5-1.5B-Instruct. The talk presents the base-model study, so one spoken sentence and the backup slide must cover the change.

## 38. Deck rebuilt (Nov 30, night)

Same link, version 10: https://claude.ai/artifact/Hh6fYdi3yCTusbZv2ixh1M. 15 content slides, a thank-you slide and one backup slide on the instruct-model run. Larger type, one message per slide, click-by-click builds on the post-training map and the three method slides. All solve rates use the corrected reader (entry 37); slide 14 uses the final 300-item base-model human grades; a cost slide was added. Speaker split is still a proposal (Ashrith 1-3, 6, 11, 14; Sai 4, 5, 9, 10, 15; Chandra 7, 8, 12, 13), about 11.5 minutes by the note timings. Not yet done: rehearsal timing, McNemar tests with the corrected reader, the team's confirmation of the speaker split.

## 39. Checks after the deck rebuild (Nov 30, night)

**McNemar tests with the corrected reader** (exact, each seed against the base model; p for seeds 1, 2, 3):

| Method | GSM8K test | SVAMP | ASDiv |
|---|---|---|---|
| SFT | 0.012, 0.013, 0.002 (worse) | below 0.001 for all (worse) | 0.014, 0.042, 0.074 |
| DPO | 0.056, below 0.001, below 0.001 | 0.053, 1.0, 0.017 | 0.092, 0.79, 0.60 |
| GRPO | below 0.001 for all | 0.105, 0.010, 0.193 | below 0.001 for all |
| GRPO, random reward (1 seed) | 0.022 | 0.29 | 0.095 |

GRPO's SVAMP gain (+5.0 mean, 300 questions) is significant for one of three seeds only; with the original reader it was two of three.

**The leftover assistant line in the human grades.** The four DPO right answers graded 1 by consensus (A034, A061, A112, A136) were all graded 1 by both graders with the note "irrelevant statement/step", and in all four the only extra text is the leftover line "You are an AI assistant that helps people find information...". The team's rule is that this line is not a reasoning flaw, so the analysis treats these four as 2. With that rule: right answers with flawed reasoning are base 1 of 50, SFT 0, DPO 0, GRPO 0 of 50. Judge against consensus: [55,0,2], [28,10,2], [2,10,191]; 85.3% same, kappa 0.71; macro precision / recall / F1 70.9 / 71.9 / 68.9; fully valid 97.9 / 94.1 / 96.0; partly correct 50.0 / 25.0 / 33.3; invalid 64.7 / 96.5 / 77.5. The grading database itself was not changed. The line always follows the finished answer; the likely cause (not tested) is that the base model was never trained to stop and continues with a system prompt it saw often in pretraining data.

**Deck:** animated version 11 at https://claude.ai/artifact/Hh6fYdi3yCTusbZv2ixh1M; a copy with no click steps, for PowerPoint or PDF export, at https://claude.ai/artifact/GgxWnFpRA1FmywHce7kFzD. Wording changed to "base model" (not "untrained"); the DPO cause is stated as an untested hypothesis; the instruct model is mentioned only if asked. Speaker scripts total about 1,400 words (10 minutes at 140 words per minute) plus 11 clicks.

## 40. Arithmetic checker run on the base-model study; proposal checklist (Nov 30, night)

The proposal's arithmetic verification (Sai's component) had results only for the instruct-model run. `python -m src.arith_check score` was run on base and all three seeds of SFT, DPO, GRPO (base-model study). Results in `study/arith/summary_b.json` (the instruct-run `summary.json` is unchanged) and per-response files under `study/arith/b_*`.

Checker validation on the 1,319 GSM8K test reference solutions (unchanged): recovers 80.3% of the marked calculations from plain text, 3 false error flags in 3,585 extracted steps (0.1%), detects 86.0% of 500 deliberately wrong results.

Mean over seeds, GSM8K test / SVAMP / ASDiv:

| System | Calculations recomputed correct, % | Responses with a checkable calculation, % | Responses with an arithmetic error, % | Right-answer responses with an arithmetic error, % |
|---|---|---|---|---|
| Base | 98.4 / 96.9 / 98.2 | 66.6 / 40.0 / 39.0 | 3.0 / 1.7 / 1.0 | 0.8 / 0.0 / 0.2 |
| SFT | 97.6 / 94.7 / 97.8 | 90.3 / 84.7 / 77.5 | 6.4 / 6.1 / 2.2 | 0.7 / 2.0 / 0.5 |
| DPO | 98.4 / 96.6 / 97.3 | 81.8 / 63.3 / 54.9 | 3.6 / 3.3 / 1.3 | 0.7 / 0.3 / 0.2 |
| GRPO | 99.3 / 95.0 / 98.2 | 79.7 / 60.8 / 56.3 | 1.6 / 3.7 / 1.0 | 0.2 / 0.5 / 0.4 |

- Arithmetic is rarely the problem: 95 to 99% of written calculations are correct for every system, which agrees with the human graders (most first errors are "wrong operation or setup").
- SFT writes the most checkable calculations and has the most responses with an arithmetic error on GSM8K (6.4% against 3.0% for base); GRPO has the fewest (1.6%).
- The checker scores the full completion and uses the original answer reader for "right answer". Not yet done from the proposal: coverage against calculations marked by hand in a sample of model responses.

**Proposal items still open for the base-model study:** hand-marked coverage sample for the checker; the judge on seeds 2 and 3 (seed 1 only so far); weighted kappa and 95% confidence intervals for the 300-item audit; the audit has 50 right + 25 wrong answers per system (300), not the 75 + 25 (400) in the proposal; format compliance; GRPO all-correct and all-wrong group counts and the DPO pair yield need to be pulled into the report.

## 41. Proposal items completed for the base-model study; two jobs started (Nov 30, night)

**Decisions (user):** the talk is divided as in the proposal (Sai: SFT and the arithmetic checker; Ashrith: DPO and the blind grading with agreement; Chandra: GRPO and the LLM judge). Run the judge on seeds 2 and 3 (about $4.50 approved). Complete every item the proposal promised.

**Weighted kappa and confidence intervals (300-item audit).** Two graders: linear-weighted kappa 0.84, quadratic 0.89 (unweighted 0.77). Judge against consensus: linear 0.79, quadratic 0.86 as graded; 0.80 and 0.87 with the four leftover-line answers counted as 2 (entry 39). The proposal's target was weighted kappa of at least 0.6. Right answers with flawed reasoning, with Wilson 95% intervals: base 1 of 50 (0.4 to 10.5%); SFT 0 of 50 (0.0 to 7.1%); GRPO 0 of 50 (0.0 to 7.1%); DPO 4 of 50 as graded (3.2 to 18.8%), 0 of 50 under the leftover-line rule.

**Format compliance** (share of answers that end with the requested `#### <number>` line; GSM8K test / SVAMP / ASDiv): base 0.2 / 0.0 / 0.3; SFT 98.9 to 100.0 for every seed; DPO seed 1: 3.0 / 6.0 / 9.4, seed 2: 0.5 / 5.7 / 3.0, seed 3: 1.1 / 6.3 / 6.0; GRPO seed 1: 67.6 / 74.0 / 71.2, seeds 2 and 3: 0.0 on every set. Only SFT learns the format, because only SFT sees it in its targets. The GRPO reward does not ask for the format, and the seeds settled on different endings with the same solve rate. Answers that hit the 1,024-token cap: 2.0% or less for every system.

**DPO pair yield** (already in entry 14, repeated for the checklist): 5,718 of 6,725 training questions (85.0%) gave both a right and a wrong answer; 344 all right, 663 all wrong; 10,014 pairs.

**Started:**
- Judge (Claude Haiku 5.5, same frozen prompt) on all test answers of seeds 2 and 3 of SFT, DPO and GRPO: six batches of 3,793 (msgbatch_01Kzocsj91W1i68hj5NX6pPf, 01W95p16FtCXswYREu4KHahS, 01BgXtw2N27bbkNiYVbA7ruX, 015PpL8nuuLSvxCD9NT31doQ, 01NDA1vZLcW8nsAuhxKnnKFF, 01AEYUTK3dKNgxjMt4bsQHPr). The key stored in the machine environment was invalid; the key supplied in chat was used in memory only.
- DPO re-sampling experiment on the lab GPU (`src/run_study_b3.py`): both arms start from the trained DPO model (seed 1) and train one more round with the same settings; `b3_dpo_fresh` uses pairs re-sampled from that model, `b3_dpo_stale` reuses the original pairs (control for more training). This tests the hypothesis that DPO falls short because its pairs are never refreshed.

**Still open from the proposal:** checker coverage against calculations marked by hand (needs a person); GRPO all-right and all-wrong group counts from the training logs; the audit is 50 + 25 per system, not 75 + 25.

## 42. Judge on all three seeds (Nov 30, night)

Claude Haiku 5.5 graded every test answer of seeds 2 and 3 of SFT, DPO and GRPO (22,758 answers, none failed or malformed, $3.90 by the script's price table). With seed 1 (entry 30) the judge now covers every system and seed, as the proposal promised. Mean and standard deviation over 3 seeds; base is one model.

| System | Fully valid reasoning, % (GSM8K test / SVAMP / ASDiv) | Right answers with flawed reasoning, % | Right answer and valid reasoning, % |
|---|---|---|---|
| Base | 64.5 / 72.0 / 81.6 | 3.5 / 6.7 / 3.6 | 61.2 / 69.7 / 76.4 |
| SFT | 57.1 (0.6) / 61.1 (0.5) / 77.0 (0.4) | 7.0 / 7.4 / 4.5 | 56.8 / 61.1 / 76.0 |
| DPO | 66.9 (3.0) / 66.2 (2.0) / 79.4 (0.6) | 5.6 / 9.6 / 5.9 | 66.0 / 64.9 / 75.8 |
| GRPO | 75.2 (1.1) / 75.3 (1.9) / 86.5 (1.3) | 3.5 / 7.6 / 3.8 | 75.1 / 75.3 / 84.6 |

- The seed-1 picture holds across seeds: GRPO has the most valid reasoning on every set (+10.7 / +3.3 / +4.9 over base) and its right answers are flawed no more often than the base model's on GSM8K and ASDiv.
- SFT has less valid reasoning than base on every set, with very little spread between seeds.
- DPO: with three seeds its valid reasoning on GSM8K is 2.4 points above base (seed 1 alone was 0.6 below); it stays below base on SVAMP and ASDiv.
- "Right answer" in this table uses the original answer reader.
- The DPO re-sampling experiment is still sampling (about 5 hours for the 6,725 x 8 answers at the current speed).

## 43. Time per seed, and a second grading round (Nov 30, night)

**Training time per seed, base-model study** (from each run's `train_stats.json`; GRPO from the Modal runs in entry 12):

| Method | Seed 1 | Seed 2 | Seed 3 | GPU | Peak memory |
|---|---|---|---|---|---|
| SFT (2 epochs, 212 updates) | 5.5 min | 5.6 min | 5.5 min | lab RTX PRO 6000 | 13.6 GB |
| DPO (2 epochs, 314 updates) | 34.7 min | 35.7 min | 36.8 min | lab RTX PRO 6000 | 31.1 GB |
| GRPO (210 updates) | not recorded | 57.7 min | 50.6 min | rented H100 | about 59 GB (pilot run) |

DPO also needs its answers sampled once before training, shared by all seeds: 5 hours 6 minutes on the lab GPU for 6,725 questions x 8 answers (`b_dpo_data.log`, Nov 26 21:22 to Nov 27 02:28).

**Inference time** (lab GPU, batched greedy decoding, 1,024-token cap, from the start and end times of each evaluation log, model loading included). Seed-1 and GRPO runs also scored the 748 validation questions, so the comparable figure is seconds per question:

| System | Questions | Minutes | Seconds per question | Mean answer length, GSM8K test (tokens) |
|---|---|---|---|---|
| Base | 4,541 | 22.8 | 0.30 | 188 |
| SFT seed 2 / 3 | 3,793 | 15.8 / 15.2 | 0.25 / 0.24 | 98 / 99 |
| DPO seed 1 / 2 / 3 | 4,541 / 3,793 / 3,793 | 30.8 / 23.4 / 19.4 | 0.41 / 0.37 / 0.31 | 233 / 233 / 202 |
| GRPO seed 1 / 2 / 3 | 4,541 each | 17.4 / 18.3 / 20.3 | 0.23 / 0.24 / 0.27 | 184 / 194 / 231 |

SFT seed 1's log spans 98 minutes because other jobs shared the GPU; it is left out. So the whole test suite (3,793 questions) takes about 15 to 25 minutes per model.

**Second grading round ("Audit B2").** Page: https://claude.ai/artifact/6ZTtf3vtfuZ78QZtBjtEwm (private until shared; key in `study/audit_b2/key.json`, seed 2028, no overlap with the first 300).
- 100 more right answers (25 per system: 8 GSM8K, 8 SVAMP, 9 ASDiv), each graded blind by two people, third settles. With the first round this gives the 75 right + 25 wrong per system that the proposal states. Load: Sai 67, Ashrith 67, Chandra 66 grades.
- 40 answers for the calculation check (10 GSM8K test answers per system): the grader ticks any line the script extracted that is not a real calculation and counts the calculations the script missed. This gives the checker's coverage on model answers, as the proposal states.
- Rule agreed by the team: the leftover "You are an AI assistant..." line is not a reasoning flaw.

## 44. Total time per method, in hours (Nov 30, night)

Correction to entry 43: GRPO seed 1 is the learning-rate 1e-5 pilot run, 57.5 minutes (entry 11 table), so all three GRPO seeds are recorded: 57.5, 57.7, 50.6 minutes.

Total wall-clock per method for the base-model study, counting everything needed to get the three final models (preparation, tuning runs, three seeds):

| Method | Preparation | Tuning runs | Three seeds | Total |
|---|---|---|---|---|
| SFT | none | 9 runs (3 learning rates x 3 epoch counts), 49 min; seed 1 is the selected run | seeds 2 and 3: 11 min | about 1.0 h, lab GPU |
| DPO | sampling 53,800 answers: 5.1 h | 5 learning rates, 2.9 h; seed 1 is the selected run | seeds 2 and 3: 1.2 h | about 9.2 h, lab GPU |
| GRPO | none | 3 learning rates, 3.4 h; seed 1 is the selected run | seeds 2 and 3: 1.8 h | about 5.2 h, rented H100 (plus 1.3 h for the random-reward control) |

Inference for the full test run (3,793 questions, lab GPU, batched, model loading included; runs that also scored validation are scaled by question count): base about 19 min; SFT 15 to 16 min; DPO 19 to 26 min; GRPO 15 to 17 min.

For reference, the instruct-model study (not presented): GRPO took 3.2 hours per seed on the lab GPU (420 updates, no vLLM), DPO 35 minutes, SFT 2.8 minutes. These are the "hours" figures remembered by the team.

## 45. Project walkthrough page; GRPO after SFT started as a one-seed check (Nov 30, night)

- A step-by-step record of the whole project for the team lead, with the weak points listed: `docs/project_walkthrough.html`, published at https://claude.ai/artifact/3rzX9V87VqJ8hEhKvjdcwY (private).
- **Decision (user):** train GRPO starting from the SFT model, one seed, as a check on whether that direction is worth pursuing.
- **Run `b_sftgrpo_s1`:** starts from `b_sft_s1` (SFT on the reference solutions, seed 1), then GRPO with exactly the settings of the three GRPO seeds (learning rate 1e-5, 32 questions x 8 answers, 210 updates, correctness reward, seed 1) on a Modal H100. Started about 22:55; the first updates take about 10 seconds each (the SFT model's answers are short), so about 40 minutes and about $3. A detached script downloads the model when it finishes and scores it on validation and the three test sets on the lab GPU (`study/logs/chain_b_sftgrpo_s1.ps1`).
- Comparison points (corrected reader, GSM8K test / SVAMP / ASDiv): base 64.8 / 76.3 / 81.5; SFT seed 1 61.3 / 65.3 / 79.3; GRPO seed 1 from base 78.1 / 80.7 / 88.7.
- **GRPO group counts** (proposal item), from the Modal training stats of seed 2: of 6,720 question groups, 2,831 mixed, 3,646 all right, 243 all wrong. So by the end most groups give no learning signal. Seeds 1 and 3 still to be read from their stats files. Peak memory for seed 2: 53.7 GB allocated, 59.0 GB reserved.

## 46. GRPO after SFT (one seed) and DPO re-sampling experiment: results (Dec 1, 2026)

All numbers: exact-match solve rate (%), corrected reader (`extract_answer_v2`), seed 1 runs, GSM8K test / SVAMP / ASDiv. Validation in brackets is GSM8K validation.

| Run | GSM8K | SVAMP | ASDiv | (val) |
|---|---|---|---|---|
| Base | 64.8 | 76.3 | 81.5 | 78.5 |
| SFT s1 | 61.3 | 65.3 | 79.3 | 76.5 |
| DPO s1 | 67.6 | 71.3 | 79.9 | 80.9 |
| GRPO s1 (from base) | 78.1 | 80.7 | 88.7 | 88.0 |
| **GRPO after SFT s1** (`b_sftgrpo_s1`) | 74.4 | 79.3 | 87.7 | 87.4 |
| DPO round 2, fresh pairs (`b3_dpo_fresh`) | 59.8 | 79.0 | 84.9 | 70.6 |
| DPO round 2, old pairs (`b3_dpo_stale`) | 65.4 | 64.7 | 76.9 | 78.1 |

**GRPO after SFT.** Start = `b_sft_s1`, lr 1e-5, 210 updates, Modal H100, 80.1 min, about $6.
- Exact McNemar vs base: GSM8K +221/-95 p<0.001; SVAMP +32/-23 p=0.28; ASDiv +219/-83 p<0.001.
- vs SFT s1: better on all three sets, p<0.001.
- vs GRPO from base s1: GSM8K +88/-137 p=0.001 (worse); SVAMP p=0.64; ASDiv p=0.17.
- It keeps the SFT answer format: `#### n` in 98.6-99.7% of answers (GRPO from base: 0-70%).
- Problem: 96-97% of test generations run to the 1,024-token limit (training: 22,971 of 53,760 samples hit the limit; mean sampled length 105 -> 794 tokens). The solution itself is short (95-141 tokens after the cut). The model no longer stops after `#### n`. The reward reads only the cut text, so text after the answer costs nothing and the model lost the stop behaviour. This is NOT longer reasoning as in DeepSeek-R1-Zero. The saved predictions hold only the cut text, so the content of the extra text is not recorded.
- Effect on inference time: the full test run took about 1 hour (ASDiv alone 35 min), against 15-17 min for GRPO from base.
- Decision: GRPO after SFT gives no gain over GRPO from base (one seed). It costs more training time and more inference time. Do not move that way. Useful only if the `#### n` format is required.

**DPO re-sampling.** Fresh pairs sampled from `b_dpo_s1`: sample solve rate 69.5%, 4,672 of 6,725 questions mixed, 7,674 pairs. Both arms continue from `b_dpo_s1` (lr 1e-5, 2 epochs, seed 1).
- Fresh vs DPO s1: GSM8K +145/-248 p<0.001 (worse); SVAMP +48/-25 p=0.010 (better); ASDiv +243/-135 p<0.001 (better).
- Old pairs vs DPO s1: GSM8K p=0.10; SVAMP p=0.017 (worse); ASDiv p<0.001 (worse).
- Fresh vs old pairs: GSM8K worse (p<0.001), SVAMP and ASDiv better (p<0.001).
- Fresh vs base: GSM8K worse (p<0.001), SVAMP p=0.36, ASDiv better (p<0.001).
- Reading: one seed, mixed result. Fresh pairs repair the loss on SVAMP/ASDiv but lower GSM8K (validation also falls, 80.9 -> 70.6, so by the validation rule this model would not be selected). A second round with old pairs only makes the model worse. Re-sampling does not make DPO reach GRPO.

## 47. SFT on own correct answers vs base (McNemar), deck slide added, DPO after SFT started (Dec 1, 2026)

**SFT on the model's own correct answers (`b2_sft`, 3 seeds), corrected reader, exact McNemar vs base.**
- GSM8K: 68.5 / 68.1 / 67.0 against 64.8; p = 0.0005 / 0.002 / 0.031 (better, all seeds).
- SVAMP: 77.3 / 79.7 / 78.0 against 76.3; p = 0.71 / 0.076 / 0.42 (not proven).
- ASDiv: 82.8 / 82.5 / 83.0 against 81.5; p = 0.036 / 0.088 / 0.011.
- DPO follow-up (`b2_dpo`): GSM8K p = 0.0005 / 0.0007 / 0.006 (better); SVAMP worse for seeds 1 and 3 (p = 0.022, 0.027); ASDiv better only for seed 3.

**Deck.** New slide "SFT beats the base model when it trains on the model's own correct answers" added after the SFT memorization slide (animated deck, version 13, 18 slides). DPO and conclusion slides now state the fresh-pairs result instead of "not yet tested".

**DPO after SFT (`src/run_study_b4.py`).** Decision by the user: start DPO from the SFT model that beats the base (`b2_sft_s1`); the SFT model is start and reference (standard DPO setup, Rafailov et al. 2023). Few-shot prompting is postponed.
- Pairs: 8 answers per training question sampled from `b2_sft_s1`. HF sampling on the lab GPU needed about 8.5 h, so the sampling ran on Modal with vLLM (`cloud/modal_sample.py`): 53,800 answers in 583 s, mean 167.5 tokens, 79 hit the 1,024 limit, about $1. Same settings as the lab sampling (temperature 1.0, no top-p/top-k cut, repetition penalty 1.0, same stop strings); the engine differs (vLLM, not HF generate).
- vLLM 0.30 note: `VLLM_USE_FLASHINFER_SAMPLER=0` is required in this image (the FlashInfer sampler needs nvcc).
- Pair statistics (`data/study_dpo_sft`): sample solve rate 60.5%; 5,309 of 6,725 questions mixed, 988 all right, 428 all wrong; 9,005 pairs.
- Two arms, seed 1, lr 1e-5, 2 epochs, beta 0.1: `b4_sftdpo` (plain DPO) and `b4_sftdpo_nll` (plus likelihood term, Pang et al. 2024). Selection between them on validation only. Training on the lab GPU started 12:34.

## 48. New deck built from the agreed story (Dec 1, 2026)

Flow decided by the user: title slide with handwriting strip (base model wrong, tuned model right) -> same question answered by all four models (click steps) -> data and metric -> SFT (how, result) -> DPO (how, result, time, how to improve) -> GRPO (why, how) -> all three compared -> cost and time -> coin-flip control -> arithmetic script -> LLM judge -> hand grading -> extra experiments -> conclusion and how to improve -> thank you -> backup (per-test-set table; instruct study, hidden).
Speakers follow the proposal: Sai SFT + arithmetic script + conclusion; Ashrith DPO + hand grading; Chandra opening, GRPO, cost, judge.

Rules applied: one combined number per model (all 3,793 test questions pooled), bars from zero with the base model as first bar, no plus/minus point charts, text 32 px or larger, slide number on every slide, one-run results labelled "1 run".

Pooled numbers used (exact-match solve rate %, corrected reader, mean of runs): base 75.3; SFT reference 72.1; SFT own answers 77.2; DPO 76.7 (75.0/78.4/76.6); DPO 3x pairs + NLL 77.4; DPO fresh pairs 75.7 (1 run); GRPO 84.0 (84.4/83.8/83.9); coin-flip GRPO 76.9 (1 run); GRPO after SFT 82.4 (1 run).
Pooled judge (answers with fully valid reasoning %, all 3 runs): base 74.9; SFT 68.8; DPO 74.0; GRPO 81.7. SFT on own answers seed 1: 76.2.
Pooled arithmetic script (answers with a wrong calculation %): base 1.8; SFT 4.0; DPO 2.2; GRPO 1.4. Step accuracy 98.3 / 97.5 / 97.9 / 98.7.

Deck source: scratchpad `build_deck2.py` (generator) -> 19 slides. All slides were rendered with headless Edge and checked before publishing. The DPO-after-SFT bar is left out until the run finishes.

## 49. DPO after SFT, plain DPO arm: result (Dec 1, 2026)

`b4_sftdpo`: start and reference = `b2_sft_s1`; 9,005 pairs sampled from that model; lr 1e-5, 2 epochs, beta 0.1, seed 1. Training took 77 min on the lab GPU (the first-round DPO runs took about 35 min; GPU memory was at 96.8 of 97.9 GB during this run, cause not checked).

Exact-match solve rate (%), corrected reader, GSM8K test / SVAMP / ASDiv / all 3,793 pooled (validation in brackets):
- Base 64.8 / 76.3 / 81.5 / 75.3 (78.5)
- SFT on own answers s1 (start model) 68.5 / 77.3 / 82.8 / 77.4 (81.3)
- **DPO after SFT** 68.8 / 71.0 / 80.3 / **75.6** (81.3)

Exact McNemar, DPO after SFT vs its start model: GSM8K +171/-166 p=0.83; SVAMP +26/-45 p=0.032 (worse); ASDiv +165/-218 p=0.008 (worse). Vs base: GSM8K p=0.006 (better), SVAMP p=0.068, ASDiv p=0.23.
Stop behaviour is intact: 0.3-1.3% of answers reach the 1,024-token limit.
Reading: starting DPO from the better SFT model gives no gain (one run). Validation did not move (81.3 -> 81.3). The same pattern as first-round DPO: no gain outside GSM8K, loss on SVAMP. The second arm (`b4_sftdpo_nll`, with the likelihood term) is training.

Deck revision the same day: new slide "Before training: the base model forgets a step"; "after training" slide with three answers; an analogy example with timed steps under each method flow (SFT: copy the teacher's solution; DPO: a right and a wrong answer side by side; GRPO: 8 tries marked by a teacher; examples are illustrations); cost slide now leads with the total hours (SFT 1.0 h, DPO 9.2 h, GRPO 5.2 h); DPO-after-SFT bar added (75.6, 1 run).

## 50. DPO after SFT, likelihood-term arm: result; selection (Dec 1, 2026)

`b4_sftdpo_nll`: same as `b4_sftdpo` plus the log-likelihood term on the chosen answer (weight 1.0, Pang et al. 2024). Training 80.5 min on the lab GPU.

Exact-match solve rate (%), corrected reader, GSM8K test / SVAMP / ASDiv / pooled 3,793 (validation):
- Start model `b2_sft_s1`: 68.5 / 77.3 / 82.8 / 77.4 (81.3)
- Plain DPO after SFT: 68.8 / 71.0 / 80.3 / 75.6 (81.3)
- **DPO + NLL after SFT: 71.5 / 72.3 / 83.3 / 78.4 (84.8)**

Selection on validation: the NLL arm (84.8 > 81.3). Exact McNemar vs its start model: GSM8K +168/-128 p=0.023 (better); SVAMP +24/-39 p=0.077; ASDiv +169/-156 p=0.51. Vs base: GSM8K p<0.001, ASDiv p=0.031 (better), SVAMP p=0.16. Answers stop correctly (0.4-0.7% reach the limit; mean 136-195 tokens).
Reading (one run): the standard setup (DPO from an SFT start, pairs from that start, NLL term) is the best DPO result so far, 78.4 pooled, but still below GRPO (84.0). The deck now shows this arm (selected on validation) in place of the plain arm.

## 51. Deck rebuilt on the reference flow (Dec 1, 2026)

The team lead approved the flow of `presentation/` (reference deck pushed from another agent, commit 8dbb0ba). The Slides artifact deck was rebuilt on that flow with three changes: (1) one color per meaning on every slide (base grey, SFT blue, DPO orange, GRPO purple; green/red only for right/wrong; cost phases and table highlights in neutral navy shades, not method colors); (2) click steps only where a step must wait (trained answer on slide 2; steps 2-3 or 2-4 on the three method slides), no per-element builds; (3) current numbers: DPO after SFT shows the validation-selected arm (DPO + NLL, 78.4, 1 run) in place of 75.6.
21 slides: cover, problem, data, SFT how/results, DPO how/results/cost, GRPO how, main result, proof, patterns, cost, arithmetic, judge, hand grading, bonus, conclusion, thanks, backup per test set, backup Instruct (hidden). Speaker split as in presentation/README.md; notes total about 13 min.
Generator: `presentation/html_deck/build_deck3.py`.

## 52. Deck review changes from the team lead (Dec 1, 2026)

- Cover: white background, the handwriting animation strip at the top again (base answer struck out, trained steps appear), "Team 11" under the title, names at the bottom.
- Problem slide: the question shows alone first; click 1 shows the base answer, click 2 the answer after GRPO. Bottom lines removed.
- Footnote lines (`.src`) removed from all main slides; the facts moved to speaker notes. Each chart now names its measure above the legend.
- Method slides (SFT, DPO, GRPO): the plain explanation of each step, with its classroom analogy, is always visible at the top; the zoo example is below and appears one box per click (3, 3 and 4 clicks). The "catch" lines are removed.
- Wording: "teacher solution" is now "reference solution" (the worked solution that comes with each GSM8K question). "Coin-flip score" is now "random score".
- Proof slide rewritten as a control test: real score (1 if the final number is right, 0 if wrong) against a random score (the answer is not checked); 76.9 against 84.0.
- Patterns slide: the marbles question from slide 2 shows first; the three answers appear one per click.
- Conclusion (now white): the best 3-run version of each method against the base model (SFT own answers 77.2, DPO 3× pairs + NLL 77.4, GRPO 84.0), one cause per method, one improvement per method.
- Data slide metric card: each question scores 1 if the final number equals the gold answer, else 0; the solve rate is the percentage of 1s.

## 53. Project guide; hand-grading agreement in the two-way view (Dec 1, 2026)

- Project guide written for the team (first principles, data and model sources, packages, training pseudocode, GPUs and Modal, scoring, statistics, checks, results, proposal check, cost): https://claude.ai/artifact/J5Ss4ys8CYJLjC4MVPJ4bQ (private until shared).
- Hand grading, "fully valid (2)" against "not fully valid (0 or 1)", computed from the counts in entries 35 and 39: the two first grades differ on 16 of 300 items (20 of the 36 differences were 0 vs 1, which this view merges), so 94.7% agreement; judge against the settled grades (leftover-line rule) 284 of 300, 94.7%, kappa 0.88. The three-grade figures (88.0%, kappa 0.77; judge 85.3%, kappa 0.71) are low mainly because of grade 1. Kappa for the two people in the two-way view needs the raw grades and was not computed.
- Proposal items still open: Audit B2 grading (100 right answers + 40-answer calculation-coverage sample); GRPO group counts for seeds 1 and 3.

## Open points for the report

- State the decoding change and why, and report Part A under both settings.
- Training time and GPU memory are not comparable across methods: GRPO trained on a cloud H100 with vLLM, SFT and DPO on the lab GPU.
- The professor's presentation preferences: say "exact-match solve rate", not "accuracy"; one decimal; lead each slide with the insight; macro precision, recall and F1 where there are classes (reasoning grades, judge versus human).

## 54. Deck: changes from Ashrith's comments (2026-12-02)

- Slide 3 (data): now shows GSM8K total 8,792 = 7,473 train (85%) + 1,319 test (15%), then the 90/10 split of train into 6,725 training and 748 validation. Speaker notes updated.
- Slide 4 (SFT how): the example line now says 'Base model writes: 21 + 63 = 84'. Speaker notes updated.
- Comment watch is on for the deck; comments sent to Claude get an answer in their thread.


## 55. Final report drafted (2026-12-03)

- `report/Team11_Final_Report.docx`, built by `report/build_report.py`; figures by `report/make_figures.py` (grouped bars from the corrected-reader numbers, the model diagram, the three-method diagram, the judge-vs-human confusion matrix). 11 pt Calibri body, single spacing, single column, 0.9 in margins, IEEE citations numbered in order of first use (35 references). Word layout: 11 pages plus a few lines on page 12 (limit 8 to 12).
- Sections follow the professor's guidelines: introduction with problem statement, background from first principles and literature review; datasets with links; methodology with model diagram and hyperparameter table; results; discussion with recommendations; conclusion; references.
- Written in ASD-STE100-style simplified English, first person plural. Edited against the humanizer patterns (no dashes, no not-X-but-Y staging, no closers, no inflated words); about 30 long sentences split to 25 words or near it. Run-in bold paragraph heads are kept on purpose, as in a journal article. References at 11 pt; Word layout 11 pages plus half of page 12.
- Fact checks after the first draft: DeepSeekMath trained a reward model for GRPO (DeepSeek-R1 used rule-based rewards); GRPO rewards and DPO pair labels used the first answer reader; the 3,646 all-right groups are counted over the whole epoch; the Instruct-model cause is labelled an explanation (no control was run); the judge's valid share rose 6.8 points against 8.7 for the solve rate. Five reference details were checked by search (Qwen2.5, SimpleRL-Zoo, DAPO, ASDiv, SVAMP, plus Wei and Kwon page ranges and the Claude Haiku 5.5 docs URL); the rest are from the papers' standard citations and should get a final look.
- The professor's one question in the Dec 2 talk was to explain the slide 16 table; the report explains the confusion matrix row by row and the per-class precision, recall and F1.
- Corrections to points said in the talk: the 10.3% cap hits belong to the dropped plain all-pairs DPO variant (main DPO runs 2% or less); the random-score control is +3.0 on GSM8K (p = 0.022), so about 10 of GRPO's 13 GSM8K points come from the correctness signal; the arithmetic checker catches 86% of planted errors, so its counts are a lower bound.
- Word's PDF export hangs in the non-interactive session (as it did for the proposal); export the PDF from Word by hand before submission.

## 56. Code submission prepared (2026-12-06)

- Report edits: the highlighted abstract closing sentence and the dataset links line were reworded (now one sentence, 11 pt). Report still 12 pages.
- New notebook `Team11_SFT_DPO_GRPO.ipynb` (repo root) runs every stage through the `src/` modules: install (torch 2.11 from the cu128 index, then `requirements_core.txt`), download to `data/` and `models/` beside the notebook, data split counts, a quick check (`RUN_FULL = False`, writes only to `smoke/`), the full study (`run_study_b`, GRPO with lr 1e-5 on Linux + vLLM, follow-ups b2 to b4, GRPO after SFT), statistics, memorization probe, arithmetic checker, LLM judge (gated on `ANTHROPIC_API_KEY`, off by default), and a map from report tables to code.
- `src/stats_v2.py` added: the corrected-reader solve rates and exact McNemar tests had been computed by a scratch script, not by tracked code. It reproduces the report: pooled base 75.3, SFT 72.1, SFT own answers 77.2, DPO 76.7, DPO all pairs + NLL 77.4, DPO fresh 75.7, DPO from SFT + NLL 78.4, GRPO 84.0, random score 76.9, GRPO after SFT 82.4, and every McNemar p in the report.
- `scripts/download.py` now downloads Qwen2.5-1.5B (base) by default and skips files already present. README rewritten for the base-model study. `scripts/make_submission.ps1` builds `submission/Team11_Code.zip` (code only; refuses to package anything that looks like an API key).
- Human grades and judge outputs cannot be re-created by code (people graded the answers; the judge is a paid API); the notebook says so.

## 57. Report: best versions named and run settings stated (2026-12-06)

- Conclusion now names the best three-run versions: SFT on the model's own right answers (77.2%) and DPO on every distinct pair with the likelihood term (77.4%), plus DPO from that SFT model with the likelihood term (78.4%, one run), which Section 4.3 calls the best DPO.
- Section 3.4 now says the three runs of a version use the same settings and differ only in the seed.
- The follow-up settings were not in the report and differ from Table 2; now stated: SFT on own answers lr 1e-5, 3 epochs; DPO all pairs + likelihood term lr 1e-5, 1 epoch (both chosen on validation pilots, entry for `b2_*`); DPO from SFT uses the Table 2 DPO settings (lr 1e-5, 2 epochs, beta 0.1).
- The added line pushed the 4.3 heading and Fig. 4 to the next page (13 pages). Fig. 4 width 5.6 -> 5.1 in fixes it; report is 12 pages again. Same changes made in `report/build_report.py`; code zip rebuilt (46 files, 105 KB).

## 58. Code submission: figure and report code left out (2026-12-06)

- Request (user): leave out the code that only made report artifacts. Removed from the zip: `report/build_report.py`, `report/make_figures.py`, `src/make_figures.py`, and the legacy Instruct-setup `src/analyze.py` and `src/compare.py` (tables and bar charts). They stay in the repo.
- Kept `src/build_audit.py` and `src/audit_page/template.html`: they draw the 300-answer sample that the judge is compared on (Table 7), and `src/judge.py` reads that page.
- Notebook section 7 no longer calls `src.make_figures`; README code map updated. Notebook JSON checked, all 12 code cells compile. Zip now 41 files, 76 KB.
