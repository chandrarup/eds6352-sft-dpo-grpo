# Final presentation (Dec 2, 2026)

`Team11_SFT_DPO_GRPO_final_deck.pptx` is the deck the team lead approved as the model for how the talk should look and flow. Every content slide builds up click by click (native PowerPoint fade-in animations). `Team11_SFT_DPO_GRPO_final_deck_no_animations.pdf` is a static copy for backup. `previews/` has one image per slide.

Use this folder as the reference when changing or rebuilding the deck. The sections below describe what the team lead asked for and the rules the deck follows.

## What the team lead asked for

- **Story first.** Open with one question answered by the base model (wrong) and, on a later click, by the trained model (right). The audience must not see the trained answer before the click. The example must be readable in 2 to 3 seconds and show the reasoning error, not only the final number.
- **Fixed order:** problem → data and split → SFT (how, then results of every SFT version) → DPO (how, results and everything tried, cost and time, why it fell short, how to improve) → GRPO (why we moved on from DPO, how it works, all three methods compared, proof and patterns, cost and time) → the checks the professor asked for (arithmetic script, LLM judge, hand grading) → bonus experiments → conclusion and how to improve.
- **Methods as pictures, not plain flows.** Each method slide shows numbered steps with a worked example (the same zoo question for all three methods) and a classroom analogy under each step:
  - SFT: practice problem → answer key at the back of the book → student copies until it matches.
  - DPO: same worksheet 8 times → teacher pins a good and a bad attempt side by side → "more of this, less of that".
  - GRPO: 8 tries → teacher only ticks or crosses → do more of what beat your own average → fresh tries the next day.
  Illustrative liberty is fine for the explanation; label illustrations as such.
- **Comparisons as grouped bars:** base model and our models side by side, per test set plus "All 3,793". No plus/minus point charts.
- **Real time, not just minutes:** the cost slide shows total hours per method (making data, choosing settings, three final runs, testing). Minutes per single run go in small text.
- **Infographic look, not cluttered:** one message per slide, large text, icons in colored circles.

## Rules from the professor

From the posted Final Project Guidelines (Teams, 11/11) and his feedback in class on 11/18, 11/23 and 11/30:

- 13 minutes to present, cut off at 15. Every member speaks, and each is graded on their own delivery. Current speaker notes total about 12 min 20 s.
- Minimal text, rely on visuals. Explain new concepts briefly; don't teach a lecture.
- Never use the word "accuracy". Our metric is the exact-match solve rate; where there are classes (the 0/1/2 reasoning grades), report per-class precision, recall and F1.
- One decimal place, at most.
- Never show validation scores, only test results.
- Show confusion matrices as percentages, and highlight the table entries you talk about.
- Give a defensible cause for every result, backed by an experiment where possible; label untested ideas as hypotheses.
- Don't mention the tokenizer.
- Give time and cost per sample and an estimate at larger scale.
- Keep the approved proposal title. State the model change (Instruct → base) up front; the backup slide explains it.

## Design system

- 16:9 widescreen (13.33 × 7.5 in). White content slides; navy (`14213D`) title and conclusion slides.
- One color per method, used everywhere: base `8D99AE` (grey), SFT `3B6FD8` (blue), DPO `E37B2C` (orange), GRPO `7A4FD0` (purple). Right `2E9E57`, wrong `D9473F`, warnings `D9A21B`.
- Fonts: Arial bold for titles (30 pt), Calibri for body text (15 to 24 pt). Titles fit on one line.
- Charts are native PowerPoint charts with one-decimal data labels and the value axis starting at zero.
- Speaker notes on every slide: speaker, seconds, number of clicks, and the script with a CLICK marker at each click.

## Slides

| # | Slide | Speaker |
|---|---|---|
| 1 | Title | Chandra |
| 2 | Same question, before and after training | Chandra |
| 3 | Data, split and metric | Sai |
| 4–5 | SFT: how it works; results of both SFT versions | Sai |
| 6–8 | DPO: how it works; results and variants; cost, cause and fixes | Ashrith |
| 9–13 | GRPO: why and how; all three compared; coin-flip proof; writing patterns; real hours | Chandra |
| 14 | Check 1: arithmetic script | Sai |
| 15 | Check 2: LLM judge | Chandra |
| 16 | Check 3: hand grading (percentage confusion matrix, per-class P/R/F1) | Ashrith |
| 17 | Bonus experiments | Ashrith |
| 18 | Conclusion and how to improve | Sai |
| 19 | Thank you | – |
| 20–21 | Backup: per-test-set table; Instruct-model study | – |

All numbers come from `docs/experiment_log.md` (corrected answer reader, entries 37 to 49).

## Rebuilding the deck

```bash
cd presentation/source
npm install                      # pptxgenjs, react-icons, react, react-dom, sharp
node build.js                    # writes deck_raw.pptx and anim.json
pip install lxml
python add_anim.py deck_raw.pptx anim.json deck.pptx   # adds the click animations
```

In `build.js`, any element created with a `step` number appears on that click; elements without one are visible from the start. `add_anim.py` turns `anim.json` into PowerPoint fade-in animations.
