## Final-answer accuracy (%), mean ± SD over seeds

| System | gsm8k | svamp | asdiv | Format (GSM8K) | Tokens (GSM8K) | Seeds |
|---|---|---|---|---|---|---|
| baseline | 68.5 | 80.7 | 84.1 | 5.2 | 283 | 1 |
| sft | 55.9 ± 0.9 | 73.1 ± 0.2 | 82.2 ± 0.6 | 79.7 | 142 | 3 |
| dpo | 69.3 ± 0.3 | 79.8 ± 0.5 | 84.8 ± 0.6 | 7.1 | 287 | 3 |
| grpo | 69.3 ± 0.2 | 79.3 ± 0.7 | 85.3 ± 0.4 | 3.8 | 293 | 3 |

## Paired McNemar tests vs baseline (Holm-adjusted across methods)

| Dataset | Seed | Method | Fixed | Broke | p | p (Holm) |
|---|---|---|---|---|---|---|
| gsm8k | 1 | sft | 100 | 273 | 1.14e-19 | 3.41e-19 |
| gsm8k | 1 | dpo | 77 | 66 | 0.403 | 0.608 |
| gsm8k | 1 | grpo | 87 | 73 | 0.304 | 0.608 |
| gsm8k | 2 | sft | 97 | 270 | 5.43e-20 | 1.63e-19 |
| gsm8k | 2 | dpo | 69 | 63 | 0.664 | 1 |
| gsm8k | 2 | grpo | 76 | 68 | 0.56 | 1 |
| gsm8k | 3 | sft | 109 | 261 | 1.66e-15 | 4.98e-15 |
| gsm8k | 3 | dpo | 74 | 59 | 0.225 | 0.449 |
| gsm8k | 3 | grpo | 75 | 64 | 0.396 | 0.449 |
| svamp | 1 | sft | 15 | 37 | 0.00319 | 0.00956 |
| svamp | 1 | dpo | 8 | 11 | 0.648 | 1 |
| svamp | 1 | grpo | 10 | 14 | 0.541 | 1 |
| svamp | 2 | sft | 14 | 37 | 0.00177 | 0.00531 |
| svamp | 2 | dpo | 8 | 12 | 0.503 | 0.654 |
| svamp | 2 | grpo | 10 | 16 | 0.327 | 0.654 |
| svamp | 3 | sft | 14 | 37 | 0.00177 | 0.00531 |
| svamp | 3 | dpo | 12 | 13 | 1 | 1 |
| svamp | 3 | grpo | 13 | 15 | 0.851 | 1 |
| asdiv | 1 | sft | 133 | 172 | 0.0294 | 0.0882 |
| asdiv | 1 | dpo | 76 | 51 | 0.0328 | 0.0882 |
| asdiv | 1 | grpo | 90 | 63 | 0.0352 | 0.0882 |
| asdiv | 2 | sft | 139 | 172 | 0.0694 | 0.139 |
| asdiv | 2 | dpo | 62 | 62 | 1 | 1 |
| asdiv | 2 | grpo | 90 | 56 | 0.00612 | 0.0184 |
| asdiv | 3 | sft | 131 | 188 | 0.00167 | 0.00502 |
| asdiv | 3 | dpo | 75 | 54 | 0.0778 | 0.156 |
| asdiv | 3 | grpo | 77 | 60 | 0.171 | 0.171 |

## Training cost (one RTX PRO 6000 Max-Q)

| Method | Train time (min) | Peak GPU memory reserved (GB) | Runs |
|---|---|---|---|
| sft | 2.8 ± 0.0 | 14.7 | 3 |
| dpo | 35.0 ± 0.2 | 84.4 | 3 |
| grpo | 193.1 ± 1.8 | 36.5 | 3 |

## SFT sweep (GSM8K validation accuracy, seed 1)

| Learning rate | Epochs | Val. accuracy |
|---|---|---|
| 2e-06 | 1 | 69.5 |
| 2e-06 | 2 | 67.8 |
| 2e-06 | 3 | 67.0 |
| 5e-06 | 1 | 65.4 |
| 5e-06 | 2 | 64.2 |
| 5e-06 | 3 | 66.4 |
| 1e-05 | 1 | 66.2 |
| 1e-05 | 2 | 65.8 |
| 1e-05 | 3 | 68.0 |

## Arithmetic step checker (mean over seeds)

| System | Dataset | Step accuracy | Steps / response | Responses with an arithmetic error | Correct answers with an arithmetic error |
|---|---|---|---|---|---|
| baseline | gsm8k | 99.3 | 2.5 | 1.7 | 0.1 |
| baseline | svamp | 95.9 | 0.9 | 2.7 | 0.0 |
| baseline | asdiv | 98.7 | 0.8 | 0.9 | 0.3 |
| sft | gsm8k | 96.2 | 2.2 | 7.7 | 1.0 |
| sft | svamp | 93.8 | 1.0 | 4.9 | 0.9 |
| sft | asdiv | 97.7 | 0.8 | 1.7 | 0.2 |
| dpo | gsm8k | 99.2 | 2.6 | 2.0 | 0.1 |
| dpo | svamp | 96.2 | 1.0 | 2.7 | 0.0 |
| dpo | asdiv | 98.5 | 0.8 | 1.1 | 0.3 |
| grpo | gsm8k | 99.1 | 2.7 | 2.1 | 0.2 |
| grpo | svamp | 96.5 | 1.0 | 3.0 | 0.0 |
| grpo | asdiv | 98.4 | 0.9 | 1.3 | 0.4 |