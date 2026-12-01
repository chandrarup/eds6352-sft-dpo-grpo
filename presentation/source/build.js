// Team 11 deck generator: pptxgenjs + an animation plan (anim.json) that add_anim.py turns into click-by-click PowerPoint animations.
const pptxgen = require("pptxgenjs");
const React = require("react");
const RDS = require("react-dom/server");
const sharp = require("sharp");
const fa = require("react-icons/fa");
const fs = require("fs");

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5 in
pres.title = "Comparing SFT, DPO, and GRPO for Mathematical Reasoning";
pres.author = "Team 11";
pres.theme = { headFontFace: "Arial", bodyFontFace: "Calibri" };

const W = 13.333;
const C = {
  ink: "14213D", muted: "5C677D", soft: "8A94A6", light: "F3F5F9", line: "D9DEE7", white: "FFFFFF",
  base: "8D99AE", sft: "3B6FD8", sftL: "A9C1F2", sftT: "EBF1FD",
  dpo: "E37B2C", dpoL: "F4C29A", dpoT: "FDF1E7",
  grpo: "7A4FD0", grpoL: "C6B3F0", grpoT: "F2EDFC",
  ok: "2E9E57", okT: "E5F4EA", bad: "D9473F", badT: "FBE7E5", amber: "D9A21B", amberT: "FBF3DC",
  navy: "14213D", navy2: "1F2E52",
};
const HEAD = "Arial", BODY = "Calibri";

// ---------- animation registry ----------
const ANIM = [];
let sIdx = -1, ctr = 0;
function newSlide(bg) {
  const s = pres.addSlide();
  s.background = { color: bg || C.white };
  sIdx++; ANIM[sIdx] = [];
  return s;
}
function nm(step) {
  const n = `o${sIdx + 1}_${ctr++}`;
  if (step) { while (ANIM[sIdx].length < step) ANIM[sIdx].push([]); ANIM[sIdx][step - 1].push(n); }
  return n;
}

// ---------- icons ----------
const ICON = {};
async function icon(name, color) {
  const key = name + color;
  if (!ICON[key]) {
    const svg = RDS.renderToStaticMarkup(React.createElement(fa[name], { color: "#" + color, size: 256 }));
    const buf = await sharp(Buffer.from(svg)).resize(256, 256).png().toBuffer();
    ICON[key] = "image/png;base64," + buf.toString("base64");
  }
  return ICON[key];
}

// ---------- primitives ----------
function T(s, text, o) {
  s.addText(text, {
    x: o.x, y: o.y, w: o.w, h: o.h, isTextBox: true, margin: o.margin ?? 0,
    fontFace: o.font || BODY, fontSize: o.size || 16, color: o.color || C.ink, bold: !!o.bold, italic: !!o.italic,
    align: o.align || "left", valign: o.valign || "top", fill: o.fill ? { color: o.fill } : undefined,
    paraSpaceAfter: o.psa, lineSpacingMultiple: o.lsm, charSpacing: o.cs, fit: "none",
    objectName: nm(o.step),
  });
}
function box(s, x, y, w, h, o = {}) {
  s.addShape(o.rect ? pres.shapes.RECTANGLE : pres.shapes.ROUNDED_RECTANGLE, {
    x, y, w, h, rectRadius: o.r ?? 0.12,
    fill: { color: o.fill || C.white, transparency: o.transp || 0 },
    line: o.line ? { color: o.line, width: o.lw || 1, dashType: o.dash } : { type: "none" },
    shadow: o.shadow ? { type: "outer", color: "1B2440", opacity: 0.12, blur: 8, offset: 2, angle: 90 } : undefined,
    objectName: nm(o.step),
  });
}
function oval(s, x, y, d, fill, step) {
  s.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: fill }, line: { type: "none" }, objectName: nm(step) });
}
async function iconCircle(s, x, y, d, bg, name, step, fg = C.white) {
  oval(s, x, y, d, bg, step);
  const p = d * 0.24;
  s.addImage({ data: await icon(name, fg), x: x + p, y: y + p, w: d - 2 * p, h: d - 2 * p, objectName: nm(step), altText: name });
}
async function iconPlain(s, x, y, d, color, name, step) {
  s.addImage({ data: await icon(name, color), x, y, w: d, h: d, objectName: nm(step), altText: name });
}
function arrowR(s, x, y, w, color, step) {
  s.addShape(pres.shapes.RIGHT_ARROW, { x, y, w, h: 0.32, fill: { color }, line: { type: "none" }, objectName: nm(step) });
}
function arrowD(s, x, y, h, color, step) {
  s.addShape(pres.shapes.DOWN_ARROW, { x, y, w: 0.32, h, fill: { color }, line: { type: "none" }, objectName: nm(step) });
}
function header(s, kicker, title, kColor, dark) {
  T(s, kicker, { x: 0.6, y: 0.32, w: 12, h: 0.3, size: 13, bold: true, color: kColor || C.muted, cs: 1.5 });
  T(s, title, { x: 0.6, y: 0.62, w: 12.1, h: 0.75, size: 30, bold: true, font: HEAD, color: dark ? C.white : C.ink });
}
function pageNum(s, n, dark) {
  T(s, String(n), { x: 12.33, y: 7.02, w: 0.5, h: 0.3, size: 11, color: dark ? "A9B4C8" : C.soft, align: "right" });
}
function caption(s, text, y = 6.98, step) {
  T(s, text, { x: 0.6, y, w: 11.4, h: 0.32, size: 12, color: C.muted, step });
}
function chip(s, x, y, w, h, text, fill, color, o = {}) {
  box(s, x, y, w, h, { fill, r: o.r ?? 0.08, step: o.step, line: o.line });
  T(s, text, { x, y, w, h, size: o.size || 16, bold: o.bold ?? true, color, align: "center", valign: "middle", step: o.step, font: o.font });
}

// clustered bars, base first. values to one decimal.
function bars(s, o) {
  const data = o.series.map((sr) => ({ name: sr.name, labels: o.cats, values: sr.values }));
  s.addChart(pres.charts.BAR, data, {
    x: o.x, y: o.y, w: o.w, h: o.h, barDir: "col", barGrouping: "clustered",
    chartColors: o.series.map((sr) => sr.color), barGapWidthPct: o.gap ?? 55, barOverlapPct: -8,
    showValue: true, dataLabelFormatCode: "0.0", dataLabelPosition: "outEnd", dataLabelFontSize: o.lsize || 12,
    dataLabelColor: C.ink, dataLabelFontFace: BODY,
    valAxisHidden: true, valAxisMinVal: 0, valAxisMaxVal: o.max || 100, valGridLine: { style: "none" },
    catAxisLabelFontSize: 15, catAxisLabelColor: C.ink, catAxisLabelFontFace: BODY, catAxisLineShow: true,
    catAxisLineColor: C.line,
    showLegend: o.legend ?? true, legendPos: "t", legendFontSize: 14, legendFontFace: BODY, legendColor: C.ink,
    objectName: nm(o.step),
  });
}
// horizontal bar rows drawn as shapes (one row per click when step given)
function hbars(s, o) {
  const max = o.max || 100;
  o.rows.forEach((r, i) => {
    const y = o.y + i * o.rowH;
    const st = r.step;
    const lab = r.sub ? [{ text: r.label, options: { breakLine: true } }, { text: r.sub, options: { fontSize: 12, color: C.muted } }] : r.label;
    T(s, lab, { x: o.x, y, w: o.labelW, h: o.barH, size: r.lsize || 15, bold: !!r.bold, valign: "middle", color: C.ink, step: st });
    const bw = Math.max(0.05, (r.value / max) * o.barW);
    box(s, o.x + o.labelW + 0.15, y + 0.06, o.barW, o.barH - 0.12, { fill: C.light, r: 0.06, step: st });
    box(s, o.x + o.labelW + 0.15, y + 0.06, bw, o.barH - 0.12, { fill: r.color, r: 0.06, step: st });
    T(s, r.text ?? r.value.toFixed(1), { x: o.x + o.labelW + 0.25 + bw, y, w: 1.2, h: o.barH, size: 16, bold: true, valign: "middle", color: C.ink, step: st });
    if (r.note) T(s, r.note, { x: o.x + o.labelW + 0.15 + o.barW + 0.25, y, w: o.noteW || 3, h: o.barH, size: 14, color: C.muted, valign: "middle", step: st });
  });
}

// step column used on the three method slides: number badge, label, example card, analogy tile
async function stepCol(s, o) {
  const { x, w, n, color, tint, step } = o;
  oval(s, x, o.y, 0.5, color, step);
  T(s, String(n), { x, y: o.y, w: 0.5, h: 0.5, size: 20, bold: true, color: C.white, align: "center", valign: "middle", step });
  T(s, o.label, { x: x + 0.62, y: o.y, w: w - 0.62, h: 0.5, size: 19, bold: true, font: HEAD, valign: "middle", step });
  box(s, x, o.cardY, w, o.cardH, { fill: C.white, line: C.line, shadow: true, step });
  await o.card(s, x + 0.18, o.cardY + 0.15, w - 0.36, o.cardH - 0.3, step);
  // analogy tile
  box(s, x, o.anaY, w, o.anaH, { fill: tint, step });
  await iconCircle(s, x + 0.15, o.anaY + (o.anaH - 0.55) / 2, 0.55, color, o.anaIcon, step);
  T(s, o.ana, { x: x + 0.82, y: o.anaY + 0.08, w: w - 0.95, h: o.anaH - 0.16, size: 15, valign: "middle", color: C.ink, step });
}
function numChip(s, x, y, val, okv, step, w = 0.62) {
  const ok = val === okv;
  chip(s, x, y, w, 0.46, String(val), ok ? C.okT : C.badT, ok ? C.ok : C.bad, { step, size: 18 });
}

(async () => {
  // =====================================================================
  // 1. Title
  let s = newSlide(C.navy);
  T(s, "EDS 6352 · NATURAL LANGUAGE PROCESSING · FALL 2026 · TEAM 11", { x: 0.7, y: 0.6, w: 9, h: 0.35, size: 14, bold: true, color: "A9B4C8", cs: 1.5 });
  s.addText([
    { text: "Comparing ", options: { color: C.white } },
    { text: "SFT", options: { color: "8FB0F5" } },
    { text: ", ", options: { color: C.white } },
    { text: "DPO", options: { color: "F5AA6E" } },
    { text: ", and ", options: { color: C.white } },
    { text: "GRPO", options: { color: "B39BF2" } },
    { text: " for Mathematical Reasoning", options: { color: C.white } },
  ], { x: 0.7, y: 1.35, w: 6.9, h: 2.6, fontFace: HEAD, fontSize: 40, bold: true, valign: "top", isTextBox: true, margin: 0, objectName: nm() });
  T(s, "Chandra Rup Daka  ·  Ashrith Vadde  ·  Sai Shreya Reddy Pasam", { x: 0.7, y: 4.45, w: 7, h: 0.4, size: 18, color: "D5DBE6" });
  T(s, "Qwen2.5-1.5B · GSM8K · three ways to post-train a small model for math", { x: 0.7, y: 4.95, w: 7, h: 0.4, size: 15, color: "A9B4C8" });
  // three method chips on the right
  const tm = [
    ["SFT", "copy a worked solution", C.sft, "FaCopy"],
    ["DPO", "compare a right and a wrong answer", C.dpo, "FaBalanceScale"],
    ["GRPO", "try, get a score, try again", C.grpo, "FaRedo"],
  ];
  for (let i = 0; i < 3; i++) {
    const y = 1.45 + i * 1.35;
    box(s, 8.25, y, 4.4, 1.1, { fill: C.navy2 });
    await iconCircle(s, 8.45, y + 0.2, 0.7, tm[i][2], tm[i][3]);
    T(s, tm[i][0], { x: 9.35, y: y + 0.14, w: 3.2, h: 0.42, size: 22, bold: true, font: HEAD, color: C.white });
    T(s, tm[i][1], { x: 9.35, y: y + 0.55, w: 3.2, h: 0.4, size: 15, color: "C9D1DF" });
  }
  s.addNotes(`CHANDRA · 15 s
Good evening. We are Team 11: Chandra, Ashrith and Sai. Our project compares three ways to post-train a small language model for math word problems: SFT, DPO and GRPO. Each of us trained one of them. First, the problem we want to fix.`);

  // =====================================================================
  // 2. Hook: before vs after
  s = newSlide();
  header(s, "THE PROBLEM", "Same question, before and after training");
  box(s, 0.6, 1.5, 12.13, 1.05, { fill: C.light });
  await iconPlain(s, 0.85, 1.77, 0.5, C.ink, "FaQuestionCircle");
  T(s, "Mazie gives 52 marbles to twins Dallas and Darla. Dallas has 21 left after he dropped 4. How many did Darla get?",
    { x: 1.55, y: 1.55, w: 11, h: 0.95, size: 22, valign: "middle", bold: true });
  // before
  const bx = 0.6, ax = 6.88, cw = 5.85, cy = 2.85, ch = 3.4;
  box(s, bx, cy, cw, ch, { fill: C.white, line: C.base, lw: 1.5, shadow: true, step: 1 });
  await iconCircle(s, bx + 0.3, cy + 0.25, 0.6, C.base, "FaRobot", 1);
  T(s, "Base model, no training", { x: bx + 1.05, y: cy + 0.25, w: 4.5, h: 0.6, size: 20, bold: true, font: HEAD, valign: "middle", step: 1 });
  T(s, [{ text: "21 + 4 = 25", options: { breakLine: true } }, { text: "25 − 21 = 4" }],
    { x: bx + 0.4, y: cy + 1.05, w: 5, h: 1.2, size: 30, font: BODY, lsm: 1.1, step: 1 });
  chip(s, bx + 0.4, cy + 2.45, 2.6, 0.62, "Answer: 4   ✗", C.badT, C.bad, { step: 1, size: 22 });
  // error callout
  box(s, bx + 3.2, cy + 2.45, 2.45, 0.62, { fill: C.bad, r: 0.08, step: 2 });
  T(s, "Never used the 52", { x: bx + 3.2, y: cy + 2.45, w: 2.45, h: 0.62, size: 18, bold: true, color: C.white, align: "center", valign: "middle", step: 2 });
  // after
  box(s, ax, cy, cw, ch, { fill: C.white, line: C.grpo, lw: 2, shadow: true, step: 3 });
  await iconCircle(s, ax + 0.3, cy + 0.25, 0.6, C.grpo, "FaGraduationCap", 3);
  T(s, "Same model after GRPO training", { x: ax + 1.05, y: cy + 0.25, w: 4.7, h: 0.6, size: 20, bold: true, font: HEAD, valign: "middle", step: 3 });
  T(s, [
    { text: "1. Mazie starts with 52.", options: { breakLine: true } },
    { text: "2. Dallas got 21 + 4 = 25.", options: { breakLine: true } },
    { text: "3. Darla got 52 − 25 = 27." },
  ], { x: ax + 0.4, y: cy + 1.0, w: 5.3, h: 1.4, size: 24, lsm: 1.05, step: 3 });
  chip(s, ax + 0.4, cy + 2.45, 2.8, 0.62, "Answer: 27   ✓", C.okT, C.ok, { step: 3, size: 22 });
  T(s, "Which training method teaches this best, and why?", { x: 0.6, y: 6.45, w: 12.1, h: 0.45, size: 20, bold: true, color: C.grpo, align: "center", step: 4 });
  caption(s, "Real GSM8K test question (shortened) and real answers of our models (shortened).", 6.98);
  pageNum(s, 2);
  s.addNotes(`CHANDRA · 40 s · 4 clicks
Here is one grade-school question. Mazie gives fifty-two marbles to twins; Dallas has twenty-one left after dropping four. How many did Darla get?
CLICK – This is our model before any training. Twenty-one plus four is twenty-five, then twenty-five minus twenty-one is four. Answer four: wrong.
CLICK – It never used the fifty-two. The arithmetic is fine; the plan is wrong.
CLICK – The same model after GRPO training: it starts from what is given, finds Dallas's twenty-five, and subtracts it from fifty-two. Twenty-seven, correct.
CLICK – So our question: which post-training method teaches this best, and why.`);

  // =====================================================================
  // 3. Data and split
  s = newSlide();
  header(s, "DATA AND METRIC", "Train on GSM8K, test on 3,793 questions");
  // left: training split
  T(s, "Training data", { x: 0.6, y: 1.6, w: 6, h: 0.4, size: 20, bold: true, font: HEAD, step: 1 });
  T(s, "GSM8K train: 7,473 grade-school word problems, each with a worked solution", { x: 0.6, y: 2.0, w: 6, h: 0.65, size: 16, color: C.muted, step: 1 });
  box(s, 0.6, 2.8, 5.4, 1.0, { fill: "3D5A80", r: 0.08, step: 1 });
  T(s, [{ text: "6,725", options: { fontSize: 26, bold: true, breakLine: true } }, { text: "training (90%)", options: { fontSize: 14 } }],
    { x: 0.6, y: 2.8, w: 5.4, h: 1.0, color: C.white, align: "center", valign: "middle", step: 1 });
  box(s, 6.05, 2.8, 0.6, 1.0, { fill: "A9B4C8", r: 0.08, step: 1 });
  T(s, "748", { x: 6.05, y: 2.8, w: 0.6, h: 1.0, size: 15, bold: true, color: C.ink, align: "center", valign: "middle", step: 1 });
  T(s, "748 validation (10%): used only to choose settings, never reported", { x: 0.6, y: 3.9, w: 6.05, h: 0.6, size: 14, color: C.muted, step: 1 });
  // right: test sets
  T(s, "Test data: never used for training", { x: 7.25, y: 1.6, w: 5.6, h: 0.4, size: 20, bold: true, font: HEAD, step: 2 });
  const tests = [["GSM8K test", 1319, "same source as training"], ["SVAMP", 300, "other source"], ["ASDiv", 2174, "other source"]];
  tests.forEach((t, i) => {
    const y = 2.1 + i * 0.68;
    T(s, [{ text: t[0], options: { bold: true, fontSize: 16, breakLine: true } }, { text: t[2], options: { fontSize: 12, color: C.muted } }],
      { x: 7.25, y, w: 2.2, h: 0.6, valign: "middle", step: 2 });
    const bw = (t[1] / 2174) * 2.3;
    box(s, 9.5, y + 0.1, bw, 0.4, { fill: "5B8E7D", r: 0.06, step: 2 });
    T(s, t[1].toLocaleString("en-US"), { x: 9.6 + bw, y, w: 0.9, h: 0.6, size: 16, bold: true, valign: "middle", step: 2 });
  });
  T(s, [{ text: "= 3,793", options: { bold: true, fontSize: 30, color: "5B8E7D" } }, { text: "  test questions", options: { fontSize: 18 } }],
    { x: 7.25, y: 4.15, w: 5.5, h: 0.6, valign: "middle", step: 2 });
  // bottom chips
  box(s, 0.6, 5.0, 6.05, 1.65, { fill: C.light, step: 3 });
  await iconCircle(s, 0.85, 5.25, 0.6, C.ink, "FaBullseye", 3);
  T(s, [{ text: "Metric: exact-match solve rate", options: { bold: true, breakLine: true } },
    { text: "% of test questions where the final number equals the gold answer" }],
    { x: 1.65, y: 5.15, w: 4.85, h: 1.35, size: 16, valign: "middle", step: 3 });
  box(s, 6.88, 5.0, 5.85, 1.65, { fill: C.light, step: 3 });
  await iconCircle(s, 7.13, 5.25, 0.6, C.ink, "FaMicrochip", 3);
  T(s, [{ text: "Model: Qwen2.5-1.5B (base)", options: { bold: true, breakLine: true } },
    { text: "Each method trained 3 times (seeds 1–3). The proposal's Instruct model was already tuned by its makers (backup slide)." }],
    { x: 7.93, y: 5.12, w: 4.65, h: 1.42, size: 15, valign: "middle", step: 3 });
  pageNum(s, 3);
  s.addNotes(`SAI · 40 s · 3 clicks
CLICK – We train on GSM8K: about seventy-five hundred grade-school word problems, each with a worked solution. Ninety percent, sixty-seven hundred twenty-five questions, is for training. The other ten percent is validation; we used it only to choose settings like the learning rate.
CLICK – We test on three sets together, three thousand seven hundred ninety-three questions: the GSM8K test set, and two sets from other sources the models never saw, SVAMP and ASDiv.
CLICK – Our metric is the exact-match solve rate: the share of test questions where the final number is right. The model is Qwen two point five, one and a half billion parameters, the base version. Our proposal named the Instruct version; we ran it first, but its makers had already trained it with these same three methods, so there was little left to learn. Every method is trained three times. Now the first method.`);

  // =====================================================================
  // 4. SFT method
  s = newSlide();
  header(s, "METHOD 1 · SFT (SUPERVISED FINE-TUNING)", "SFT: the model copies a teacher's worked solution", C.sft);
  const colW3 = 3.75, gx3 = [0.6, 4.79, 8.98];
  const colY = 1.65, cardY = 2.3, cardH = 2.25, anaY = 4.75, anaH = 1.05;
  await stepCol(s, { x: gx3[0], w: colW3, n: 1, label: "Question", color: C.sft, tint: C.sftT, step: 1, y: colY, cardY, cardH, anaY, anaH,
    anaIcon: "FaBookOpen", ana: "A practice problem in the textbook",
    card: async (sl, x, y, w, h, st) => T(sl, "A zoo has 21 penguins and twice as many polar bears. How many animals in total?", { x, y, w, h, size: 18, valign: "middle", step: st }) });
  arrowR(s, 4.4, 3.3, 0.36, C.sftL, 2);
  await stepCol(s, { x: gx3[1], w: colW3, n: 2, label: "Teacher's solution", color: C.sft, tint: C.sftT, step: 2, y: colY, cardY, cardH, anaY, anaH,
    anaIcon: "FaKey", ana: "The worked answer at the back of the book",
    card: async (sl, x, y, w, h, st) => T(sl, [
      { text: "21 × 2 = 42 polar bears", options: { breakLine: true } },
      { text: "21 + 42 = 63 animals", options: { breakLine: true } },
      { text: "#### 63", options: { bold: true, color: C.sft } }], { x, y, w, h, size: 20, valign: "middle", lsm: 1.15, step: st }) });
  arrowR(s, 8.59, 3.3, 0.36, C.sftL, 3);
  await stepCol(s, { x: gx3[2], w: colW3, n: 3, label: "Copy it, word by word", color: C.sft, tint: C.sftT, step: 3, y: colY, cardY, cardH, anaY, anaH,
    anaIcon: "FaPencilAlt", ana: "The student copies it until their answer matches",
    card: async (sl, x, y, w, h, st) => {
      T(sl, [{ text: "Model writes:  ", options: { color: C.muted } }, { text: "21 + 63 = 84  ✗", options: { color: C.bad, bold: true } }], { x, y: y + 0.05, w, h: 0.45, size: 18, step: st });
      T(sl, "↓ nudged toward the teacher", { x, y: y + 0.65, w, h: 0.45, size: 16, color: C.sft, step: st });
      T(sl, [{ text: "After:  ", options: { color: C.muted } }, { text: "21 + 42 = 63  ✓", options: { color: C.ok, bold: true } }], { x, y: y + 1.3, w, h: 0.45, size: 18, step: st });
    } });
  box(s, 0.6, 6.05, 12.13, 0.72, { fill: C.amberT, step: 4 });
  await iconPlain(s, 0.82, 6.19, 0.44, C.amber, "FaExclamationTriangle", 4);
  T(s, "The catch: if the student has already memorised the book, copying it again teaches nothing new.", { x: 1.45, y: 6.05, w: 11.1, h: 0.72, size: 18, bold: true, valign: "middle", step: 4 });
  caption(s, "Real training example; the wrong first answer is a real answer of our base model.", 6.98);
  pageNum(s, 4);
  s.addNotes(`SAI · 45 s · 4 clicks
SFT in one line: the model learns by copying a teacher's worked solution.
CLICK – Step one, a training question: a zoo has twenty-one penguins and twice as many polar bears. Think of it as a practice problem in a textbook.
CLICK – Step two, the worked solution that a person wrote, like the answer at the back of the book.
CLICK – Step three: the model writes its own answer, here eighty-four, wrong. We compare it with the teacher's text word by word and nudge the model toward it. We repeat that for all sixty-seven hundred questions, twice. One run takes five and a half minutes.
CLICK – There is a catch, and it is exactly what happened to us.`);

  // =====================================================================
  // 5. SFT results
  s = newSlide();
  header(s, "SFT RESULTS", "SFT hurt with teacher solutions, helped with its own", C.sft);
  bars(s, { x: 0.45, y: 1.5, w: 7.6, h: 5.3, cats: ["GSM8K test", "SVAMP", "ASDiv", "All 3,793"],
    series: [
      { name: "Base model", values: [64.8, 76.3, 81.5, 75.3], color: C.base },
      { name: "SFT on teacher solutions", values: [61.0, 66.0, 79.6, 72.1], color: C.sftL },
      { name: "SFT on its own right answers", values: [67.9, 78.3, 82.8, 77.2], color: C.sft },
    ] });
  const sftC = [
    ["FaBullseye", C.ink, "What we expected", "Copy correct solutions → better math"],
    ["FaArrowDown", C.bad, "What happened", "Lower on all three test sets: 75.3 → 72.1"],
    ["FaBrain", C.amber, "Why", "The model had memorised 89.0% of the training questions (test: 0.0%). It learned the format, not new math."],
    ["FaRedo", C.sft, "What we changed", "It answered each question 8 times; we trained on its 25,924 right answers → 77.2"],
  ];
  for (let i = 0; i < 4; i++) {
    const y = 1.55 + i * 1.32;
    box(s, 8.3, y, 4.45, 1.18, { fill: C.light, step: i + 1 });
    await iconCircle(s, 8.45, y + 0.29, 0.6, sftC[i][1], sftC[i][0], i + 1);
    T(s, [{ text: sftC[i][2], options: { bold: true, breakLine: true } }, { text: sftC[i][3] }],
      { x: 9.2, y: y + 0.06, w: 3.45, h: 1.06, size: 14.5, valign: "middle", step: i + 1 });
  }
  caption(s, "Exact-match solve rate (%). Mean of 3 runs each.", 6.98);
  pageNum(s, 5);
  s.addNotes(`SAI · 60 s · 4 clicks
Grey is the base model, light blue is SFT on the teacher's solutions, dark blue is a second version.
CLICK – We expected the largest gain from SFT, because every solution it copies is correct.
CLICK – It went the other way: lower on all three test sets, seventy-five point three down to seventy-two point one overall.
CLICK – We tested why. We gave the base model the first half of each training question and it wrote the second half word for word for eighty-nine percent of them; for test questions, zero. It had seen this data in pretraining. So SFT only taught it the answer format: ninety-nine percent of its answers end with the four hash marks. Not new math.
CLICK – So we changed the data. The model answered each training question eight times, we kept its twenty-six thousand right answers and ran SFT on those. That is the dark blue bar: seventy-seven point two, above the base model. Ashrith continues with DPO.`);

  // =====================================================================
  // 6. DPO method
  s = newSlide();
  header(s, "METHOD 2 · DPO (DIRECT PREFERENCE OPTIMIZATION)", "DPO: prefer the right answer over the wrong one", C.dpo);
  await stepCol(s, { x: gx3[0], w: colW3, n: 1, label: "Sample 8 answers", color: C.dpo, tint: C.dpoT, step: 1, y: colY, cardY, cardH, anaY, anaH,
    anaIcon: "FaClipboardList", ana: "The student does the same worksheet 8 times",
    card: async (sl, x, y, w, h, st) => {
      T(sl, "Zoo question, final answers:", { x, y, w, h: 0.4, size: 15, color: C.muted, step: st });
      const vals = [63, 84, 63, 42, 63, 52, 63, 63];
      vals.forEach((v, i) => numChip(sl, x + (i % 4) * 0.84, y + 0.6 + Math.floor(i / 4) * 0.62, v, 63, st, 0.72));
    } });
  arrowR(s, 4.4, 3.3, 0.36, C.dpoL, 2);
  await stepCol(s, { x: gx3[1], w: colW3, n: 2, label: "Make a pair", color: C.dpo, tint: C.dpoT, step: 2, y: colY, cardY, cardH, anaY, anaH,
    anaIcon: "FaChalkboardTeacher", ana: "The teacher pins one good and one bad attempt side by side",
    card: async (sl, x, y, w, h, st) => {
      box(sl, x, y + 0.05, w, 0.85, { fill: C.okT, r: 0.08, step: st });
      T(sl, "✓  21 × 2 = 42,  21 + 42 = 63", { x: x + 0.15, y: y + 0.05, w: w - 0.2, h: 0.85, size: 17, bold: true, color: C.ok, valign: "middle", step: st });
      box(sl, x, y + 1.05, w, 0.85, { fill: C.badT, r: 0.08, step: st });
      T(sl, "✗  21 + 42 = 63,  21 + 63 = 84", { x: x + 0.15, y: y + 1.05, w: w - 0.2, h: 0.85, size: 17, bold: true, color: C.bad, valign: "middle", step: st });
    } });
  arrowR(s, 8.59, 3.3, 0.36, C.dpoL, 3);
  await stepCol(s, { x: gx3[2], w: colW3, n: 3, label: "Learn from the pair", color: C.dpo, tint: C.dpoT, step: 3, y: colY, cardY, cardH, anaY, anaH,
    anaIcon: "FaBalanceScale", ana: "“More of this, less of that”, without changing your whole style",
    card: async (sl, x, y, w, h, st) => {
      T(sl, [{ text: "▲ ", options: { color: C.ok } }, { text: "right answer: more likely" }], { x, y: y + 0.05, w, h: 0.5, size: 18, bold: true, step: st });
      T(sl, [{ text: "▼ ", options: { color: C.bad } }, { text: "wrong answer: less likely" }], { x, y: y + 0.65, w, h: 0.5, size: 18, bold: true, step: st });
      T(sl, "…while staying close to the starting model", { x, y: y + 1.3, w, h: 0.55, size: 16, color: C.muted, step: st });
    } });
  box(s, 0.6, 6.05, 12.13, 0.72, { fill: C.amberT, step: 4 });
  await iconPlain(s, 0.82, 6.19, 0.44, C.amber, "FaExclamationTriangle", 4);
  T(s, "The catch: 10,014 pairs, made once before training and never renewed.", { x: 1.45, y: 6.05, w: 11.1, h: 0.72, size: 18, bold: true, valign: "middle", step: 4 });
  caption(s, "The 8 answers are the real samples of our base model for this training question.", 6.98);
  pageNum(s, 6);
  s.addNotes(`ASHRITH · 45 s · 4 clicks
DPO in one line: instead of copying a solution, the model is shown a right and a wrong answer and learns to prefer the right one.
CLICK – Step one: the base model answers each training question eight times, like a student doing the same worksheet eight times. For the zoo question, five answers say sixty-three, three are wrong.
CLICK – Step two: a rule checks only the final number. One right and one wrong answer to the same question make a pair, like a teacher pinning a good and a bad attempt side by side.
CLICK – Step three: training makes the right answer more likely and the wrong one less likely, while the model stays close to where it started.
CLICK – The catch: all ten thousand pairs are made once, before training, and never change.`);

  // =====================================================================
  // 7. DPO results
  s = newSlide();
  header(s, "DPO RESULTS", "DPO gained on GSM8K but lost ground on SVAMP", C.dpo);
  bars(s, { x: 0.45, y: 1.5, w: 6.4, h: 5.3, cats: ["GSM8K test", "SVAMP", "ASDiv", "All 3,793"],
    series: [
      { name: "Base model", values: [64.8, 76.3, 81.5, 75.3], color: C.base },
      { name: "DPO", values: [70.2, 72.1, 81.2, 76.7], color: C.dpo },
    ] });
  T(s, "What else we tried (all 3,793 questions)", { x: 7.1, y: 1.6, w: 5.7, h: 0.4, size: 18, bold: true, font: HEAD });
  hbars(s, { x: 7.1, y: 2.15, labelW: 2.55, barW: 2.05, barH: 0.66, rowH: 0.76, max: 100, rows: [
    { label: "Base model", value: 75.3, color: C.base },
    { label: "DPO", sub: "3 runs", value: 76.7, color: C.dpo },
    { label: "3× more pairs + extra term", sub: "3 runs", value: 77.4, color: C.dpo, step: 1, lsize: 14 },
    { label: "Fresh pairs, 2nd round", sub: "1 run", value: 75.7, color: C.dpoL, step: 2 },
    { label: "DPO started from SFT", sub: "1 run", value: 75.6, color: C.dpoL, step: 3 },
    { label: "GRPO, for reference", value: 84.0, color: C.grpo, step: 4 },
  ] });
  caption(s, "Exact-match solve rate (%). Mean of 3 runs unless marked “1 run”.", 6.98);
  pageNum(s, 7);
  s.addNotes(`ASHRITH · 45 s · 4 clicks
Grey is the base model, orange is DPO. DPO gains on GSM8K test, seventy point two against sixty-four point eight, but it is lower on SVAMP. Overall a small gain, seventy-six point seven.
On the right, what we tried to improve it.
CLICK – Three times more pairs plus an extra stabilising term: seventy-seven point four, a little better.
CLICK – Fresh pairs sampled from the trained DPO model, a second round: no overall gain, one run.
CLICK – The standard setup, DPO started from our better SFT model: also no gain, one run.
CLICK – None of them came close to GRPO at eighty-four. Here is why, and what it cost.`);

  // =====================================================================
  // 8. DPO cost, why, improve
  s = newSlide();
  header(s, "DPO COST AND LESSONS", "Most of DPO's time goes into making its pairs", C.dpo);
  // timeline 0..6 h
  const tlx = 0.9, tlw = 11.4, hr = tlw / 6, tly = 2.0;
  for (let h = 0; h <= 6; h++) {
    T(s, `${h} h`, { x: tlx + h * hr - 0.3, y: tly + 1.05, w: 0.6, h: 0.3, size: 12, color: C.muted, align: "center" });
    s.addShape(pres.shapes.LINE, { x: tlx + h * hr, y: tly + 0.95, w: 0, h: 0.1, line: { color: C.soft, width: 1 }, objectName: nm() });
  }
  s.addShape(pres.shapes.LINE, { x: tlx, y: tly + 0.95, w: tlw, h: 0, line: { color: C.soft, width: 1 }, objectName: nm() });
  box(s, tlx, tly, 5.1 * hr, 0.85, { fill: C.dpo, r: 0.06, step: 1 });
  T(s, "Sample 53,800 answers, once: 5.1 h", { x: tlx, y: tly, w: 5.1 * hr, h: 0.85, size: 20, bold: true, color: C.white, align: "center", valign: "middle", step: 1 });
  box(s, tlx + 5.1 * hr + 0.04, tly, 0.6 * hr, 0.85, { fill: C.dpoL, r: 0.06, step: 2 });
  T(s, "Train one run: 35 min", { x: tlx + 5.1 * hr - 1.6, y: tly - 0.5, w: 3.4, h: 0.4, size: 16, bold: true, align: "right", color: C.ink, step: 2 });
  T(s, "Lab GPU (RTX PRO 6000, 96 GB), standard Hugging Face generation", { x: tlx, y: tly + 1.38, w: 8, h: 0.35, size: 13, color: C.muted, step: 1 });
  const dc = [
    ["FaHourglassHalf", C.ink, "Why it falls short", "The pairs come from the starting model and never change, so it keeps learning from old mistakes."],
    ["FaFlask", C.dpo, "What we tested", "Fresh pairs from the trained model (1 run): better on SVAMP and ASDiv, worse on GSM8K."],
    ["FaRocket", C.ok, "How to improve", "A fast sampler (vLLM) made 53,800 answers in 10 min on an H100. That makes new pairs every round affordable."],
  ];
  for (let i = 0; i < 3; i++) {
    const x = 0.6 + i * 4.15;
    box(s, x, 4.05, 3.9, 2.65, { fill: C.light, step: i + 3 });
    await iconCircle(s, x + 0.25, 4.3, 0.65, dc[i][1], dc[i][0], i + 3);
    T(s, dc[i][2], { x: x + 1.05, y: 4.3, w: 2.7, h: 0.65, size: 19, bold: true, font: HEAD, valign: "middle", step: i + 3 });
    T(s, dc[i][3], { x: x + 0.25, y: 5.1, w: 3.45, h: 1.5, size: 17, step: i + 3 });
  }
  pageNum(s, 8);
  s.addNotes(`ASHRITH · 40 s · 5 clicks
CLICK – Before DPO can train at all, the model has to answer every training question eight times: fifty-three thousand eight hundred answers, five point one hours on our lab GPU.
CLICK – Training itself is only thirty-five minutes per run. So DPO's cost is mostly making data, and that data is made once.
CLICK – That is also our explanation for the small gain: the pairs come from the starting model, so it keeps learning from mistakes it no longer makes. This is a hypothesis.
CLICK – We tested it with fresh pairs: one run, mixed result.
CLICK – To improve: a fast sampling engine, vLLM, produced the same number of answers in ten minutes on a rented H100. With that, new pairs every round become affordable. That idea, fresh answers at every step, is exactly GRPO. Chandra.`);

  // =====================================================================
  // 9. GRPO method
  s = newSlide();
  header(s, "METHOD 3 · GRPO (GROUP RELATIVE POLICY OPTIMIZATION)", "GRPO: try 8 times, score each try, learn from the best", C.grpo);
  box(s, 0.6, 1.5, 12.13, 0.62, { fill: C.grpoT });
  await iconPlain(s, 0.8, 1.6, 0.42, C.grpo, "FaSyncAlt");
  T(s, [{ text: "Why we moved on from DPO: ", options: { bold: true } }, { text: "DPO learns from answers made once. GRPO makes fresh answers at every step and scores them with a simple rule." }],
    { x: 1.4, y: 1.5, w: 11.2, h: 0.62, size: 16, valign: "middle" });
  const gw = 2.85, gxs = [0.6, 3.69, 6.78, 9.87];
  const gY = 2.32, gCY = 2.92, gCH = 2.0, gAY = 5.08, gAH = 1.15;
  const tries = [63, 84, 63, 42, 63, 52, 63, 63];
  await stepCol(s, { x: gxs[0], w: gw, n: 1, label: "Try", color: C.grpo, tint: C.grpoT, step: 1, y: gY, cardY: gCY, cardH: gCH, anaY: gAY, anaH: gAH,
    anaIcon: "FaRedo", ana: "The student tries the same problem 8 times",
    card: async (sl, x, y, w, h, st) => {
      T(sl, "Current model, 8 answers:", { x, y, w, h: 0.35, size: 14, color: C.muted, step: st });
      tries.forEach((v, i) => chip(sl, x + (i % 4) * 0.62, y + 0.42 + Math.floor(i / 4) * 0.54, 0.54, 0.44, String(v), C.light, C.ink, { step: st, size: 16 }));
    } });
  await stepCol(s, { x: gxs[1], w: gw, n: 2, label: "Score", color: C.grpo, tint: C.grpoT, step: 2, y: gY, cardY: gCY, cardH: gCH, anaY: gAY, anaH: gAH,
    anaIcon: "FaCheckSquare", ana: "The teacher only ticks ✓ or crosses ✗",
    card: async (sl, x, y, w, h, st) => {
      T(sl, "Right = 1, wrong = 0", { x, y, w, h: 0.35, size: 14, color: C.muted, step: st });
      tries.forEach((v, i) => chip(sl, x + (i % 4) * 0.62, y + 0.42 + Math.floor(i / 4) * 0.54, 0.54, 0.44, v === 63 ? "1" : "0", v === 63 ? C.okT : C.badT, v === 63 ? C.ok : C.bad, { step: st, size: 16 }));
      T(sl, "Group average = 5 ÷ 8 = 0.63", { x, y: y + 1.45, w, h: 0.3, size: 14, bold: true, step: st });
    } });
  await stepCol(s, { x: gxs[2], w: gw, n: 3, label: "Compare", color: C.grpo, tint: C.grpoT, step: 3, y: gY, cardY: gCY, cardH: gCH, anaY: gAY, anaH: gAH,
    anaIcon: "FaChartLine", ana: "Do more of what beat your own average",
    card: async (sl, x, y, w, h, st) => {
      box(sl, x, y + 0.05, w, 0.72, { fill: C.okT, r: 0.08, step: st });
      T(sl, [{ text: "✓ 1 − 0.63 = +0.37", options: { bold: true, breakLine: true } }, { text: "▲ more likely", options: { fontSize: 13 } }], { x: x + 0.1, y: y + 0.05, w: w - 0.2, h: 0.72, size: 15, color: C.ok, valign: "middle", step: st });
      box(sl, x, y + 0.9, w, 0.72, { fill: C.badT, r: 0.08, step: st });
      T(sl, [{ text: "✗ 0 − 0.63 = −0.63", options: { bold: true, breakLine: true } }, { text: "▼ less likely", options: { fontSize: 13 } }], { x: x + 0.1, y: y + 0.9, w: w - 0.2, h: 0.72, size: 15, color: C.bad, valign: "middle", step: st });
    } });
  await stepCol(s, { x: gxs[3], w: gw, n: 4, label: "Repeat", color: C.grpo, tint: C.grpoT, step: 4, y: gY, cardY: gCY, cardH: gCH, anaY: gAY, anaH: gAH,
    anaIcon: "FaSyncAlt", ana: "Next day: fresh tries from a better student",
    card: async (sl, x, y, w, h, st) => {
      T(sl, [{ text: "New answers from the updated model", options: { bold: true, breakLine: true } },
        { text: "210 rounds × 32 questions × 8 answers", options: { color: C.muted } }], { x, y: y + 0.1, w, h: 1.5, size: 16, valign: "middle", step: st });
    } });
  T(s, "No teacher solution and no trained reward model: only a check of the final number.", { x: 0.6, y: 6.42, w: 12.1, h: 0.4, size: 16, bold: true, color: C.grpo, align: "center", step: 5 });
  caption(s, "Answers shortened from the real samples of our base model, where GRPO starts. The real update also divides by the spread of the scores.", 6.98);
  pageNum(s, 9);
  s.addNotes(`CHANDRA · 55 s · 5 clicks
DPO learned from answers made once. GRPO removes that limit: it makes fresh answers at every step.
CLICK – Try: the current model answers a question eight times, like a student trying the same problem eight times.
CLICK – Score: a rule gives one if the final number is right and zero if it is wrong, like a teacher who only ticks or crosses. Five of eight are right, so the group average is zero point six three.
CLICK – Compare: each score minus the group average. Right answers are above the average and become more likely; wrong answers become less likely.
CLICK – Repeat: the updated model writes new answers. Two hundred ten rounds of thirty-two questions.
CLICK – So there is no teacher solution and no trained reward model, just a check of the final number. Here is how the three compare.`);

  // =====================================================================
  // 10. Main comparison
  s = newSlide();
  header(s, "MAIN RESULT", "GRPO solves the most questions on every test set", C.grpo);
  bars(s, { x: 0.45, y: 1.5, w: 8.6, h: 5.3, cats: ["GSM8K test", "SVAMP", "ASDiv", "All 3,793"], lsize: 11, gap: 45,
    series: [
      { name: "Base model", values: [64.8, 76.3, 81.5, 75.3], color: C.base },
      { name: "SFT", values: [61.0, 66.0, 79.6, 72.1], color: C.sft },
      { name: "DPO", values: [70.2, 72.1, 81.2, 76.7], color: C.dpo },
      { name: "GRPO", values: [77.8, 81.3, 88.2, 84.0], color: C.grpo },
    ] });
  box(s, 9.35, 1.6, 3.4, 2.0, { fill: C.grpoT, step: 1 });
  T(s, [{ text: "75.3% → 84.0%", options: { fontSize: 30, bold: true, color: C.grpo, breakLine: true } }, { text: "of all 3,793 questions, base model → GRPO", options: { fontSize: 15 } }],
    { x: 9.55, y: 1.7, w: 3.05, h: 1.8, valign: "middle", step: 1 });
  box(s, 9.35, 3.8, 3.4, 1.35, { fill: C.light, step: 2 });
  T(s, [{ text: "3 runs agree", options: { bold: true, breakLine: true } }, { text: "84.4 · 83.8 · 83.9" }], { x: 9.55, y: 3.85, w: 3.05, h: 1.25, size: 17, valign: "middle", step: 2 });
  box(s, 9.35, 5.35, 3.4, 1.45, { fill: C.light, step: 3 });
  T(s, [{ text: "Better than base in every run", options: { bold: true, breakLine: true } }, { text: "on GSM8K and ASDiv (McNemar p < 0.001); SVAMP in 1 of 3 runs" }],
    { x: 9.55, y: 5.4, w: 3.05, h: 1.35, size: 14.5, valign: "middle", step: 3 });
  caption(s, "Exact-match solve rate (%). Mean of 3 runs each. SVAMP and ASDiv were never used for training.", 6.98);
  pageNum(s, 10);
  s.addNotes(`CHANDRA · 40 s · 3 clicks
All four models on the three test sets. Grey is the base model, then SFT, DPO and GRPO. GRPO is the tallest bar in every group, including SVAMP and ASDiv, which it never trained on.
CLICK – Overall, seventy-five point three percent becomes eighty-four.
CLICK – The three runs agree closely.
CLICK – Against the base model, a paired McNemar test is significant in every run on GSM8K and ASDiv. SVAMP has only three hundred questions, and there it is significant in one run of three. But is it the scoring that helps, or just more training?`);

  // =====================================================================
  // 11. Proof and patterns
  s = newSlide();
  header(s, "PROOF", "Proof: the gain comes from the right-or-wrong score", C.grpo);
  bars(s, { x: 0.45, y: 1.5, w: 7.4, h: 5.3, cats: ["GSM8K test", "SVAMP", "ASDiv", "All 3,793"],
    series: [
      { name: "Base model", values: [64.8, 76.3, 81.5, 75.3], color: C.base },
      { name: "GRPO, coin-flip score (1 run)", values: [67.8, 73.0, 82.9, 76.9], color: C.grpoL },
      { name: "GRPO, real score", values: [77.8, 81.3, 88.2, 84.0], color: C.grpo },
    ] });
  const pc = [
    ["FaDice", C.grpo, "The control", "Same training, data and time, but each answer gets a random 1 or 0. It stays near the base model."],
    ["FaSlidersH", C.ink, "Step size mattered", "Our first run used a 10× smaller learning rate and gained nothing."],
    ["FaCheckDouble", C.ok, "It runs out of signal", "54.3% of the 8-answer groups were all right: nothing left to learn from them."],
  ];
  for (let i = 0; i < 3; i++) {
    const y = 1.6 + i * 1.75;
    box(s, 8.1, y, 4.65, 1.55, { fill: C.light, step: i + 1 });
    await iconCircle(s, 8.3, y + 0.42, 0.7, pc[i][1], pc[i][0], i + 1);
    T(s, [{ text: pc[i][2], options: { bold: true, breakLine: true } }, { text: pc[i][3] }], { x: 9.15, y: y + 0.08, w: 3.5, h: 1.4, size: 15, valign: "middle", step: i + 1 });
  }
  caption(s, "Exact-match solve rate (%). Group counts from GRPO run 2: 3,646 of 6,720 groups all right.", 6.98);
  pageNum(s, 11);
  s.addNotes(`CHANDRA · 45 s · 3 clicks
CLICK – We ran the same GRPO training, same data, same number of steps, but every answer got a coin-flip score. The light purple bars stay close to grey: seventy-six point nine overall. With the real score, eighty-four. So the gain comes from the right-or-wrong signal. The control is one run.
CLICK – The step size mattered: our first GRPO run used a learning rate ten times smaller and did not move.
CLICK – And a limit: in more than half of the groups all eight answers were right. Then every score equals the average and there is nothing to learn. Harder questions would help.`);

  // =====================================================================
  // 12. Patterns: how each writes
  s = newSlide();
  header(s, "PATTERNS", "Each method learned its own way of writing");
  box(s, 0.6, 1.5, 12.13, 0.6, { fill: C.light });
  T(s, "Same marbles question: 52 marbles, Dallas has 21 left after dropping 4. How many did Darla get?", { x: 0.85, y: 1.5, w: 11.7, h: 0.6, size: 16, valign: "middle", color: C.muted });
  const pat = [
    ["SFT", C.sft, C.sftT, "Dallas had 21+4 = 25 marbles.\nMazie gave 52-25 = 27 marbles to Darla.\n#### 27", "Short, copies the teacher's format", "≈100 tokens · ends with #### in 99% of answers"],
    ["DPO", C.dpo, C.dpoT, "Dallas has 21 marbles after dropping 4, so he had 21 + 4 = 25 marbles. Mazie gave 52 - 25 = 27 marbles to Darla. Mazie gave Darla 27 marbles. The final numeric answer is: 27", "Long, repeats itself", "≈230 tokens · the longest answers"],
    ["GRPO", C.grpo, C.grpoT, "1. Mazie starts with 52 marbles.\n2. Dallas received 21 + 4 = 25.\n3. Mazie gave Darla 52 - 25 = 27.", "Numbered steps from what is given", "≈180 tokens · nobody asked for the numbering"],
  ];
  for (let i = 0; i < 3; i++) {
    const x = 0.6 + i * 4.15, st = i + 1;
    box(s, x, 2.35, 3.9, 4.35, { fill: C.white, line: pat[i][1], lw: 1.5, shadow: true, step: st });
    box(s, x, 2.35, 3.9, 0.62, { fill: pat[i][1], r: 0.12, step: st });
    T(s, `After ${pat[i][0]}   ✓ 27`, { x: x + 0.2, y: 2.35, w: 3.5, h: 0.62, size: 19, bold: true, font: HEAD, color: C.white, valign: "middle", step: st });
    T(s, pat[i][3], { x: x + 0.2, y: 3.1, w: 3.5, h: 2.2, size: 17, step: st });
    box(s, x + 0.15, 5.4, 3.6, 1.15, { fill: pat[i][2], r: 0.08, step: st });
    T(s, [{ text: pat[i][4], options: { bold: true, breakLine: true } }, { text: pat[i][5], options: { fontSize: 13, color: C.muted } }],
      { x: x + 0.3, y: 5.42, w: 3.35, h: 1.1, size: 15, valign: "middle", step: st });
  }
  caption(s, "Real answers, lightly shortened. Mean answer length on GSM8K test: base 188, SFT 100, DPO 233, GRPO 184 tokens.", 6.98);
  pageNum(s, 12);
  s.addNotes(`CHANDRA · 30 s · 3 clicks
All three trained models now solve the marbles question, but they write differently.
CLICK – SFT is short and ends with the four hash marks, the format it copied.
CLICK – DPO writes long free text and repeats the answer three times.
CLICK – GRPO writes numbered steps that start from what is given. Nobody asked for the numbering; it found that this gets more answers right.`);

  // =====================================================================
  // 13. Cost and time (real hours)
  s = newSlide();
  header(s, "COST AND TIME", "Real total time: SFT 2.0 h, GRPO 6.7 h, DPO 10.7 h");
  const seg = [["Making data", "F4A259"], ["Choosing settings", "5B8E7D"], ["3 final runs", "3D5A80"], ["Testing", "A9B4C8"]];
  seg.forEach((g, i) => {
    box(s, 3.0 + i * 2.35, 1.55, 0.32, 0.32, { fill: g[1], r: 0.05 });
    T(s, g[0], { x: 3.42 + i * 2.35, y: 1.5, w: 1.9, h: 0.42, size: 15, valign: "middle" });
  });
  const rowsT = [
    ["SFT", C.sft, "lab GPU", [0, 0.8, 0.2, 1.0], 2.0],
    ["DPO", C.dpo, "lab GPU", [5.1, 2.9, 1.2, 1.5], 10.7],
    ["GRPO", C.grpo, "rented H100", [0, 3.4, 1.8, 1.5], 6.7],
  ];
  const sx0 = 2.4, pxh = 8.6 / 11;
  rowsT.forEach((r, i) => {
    const y = 2.25 + i * 1.12, st = i + 1;
    T(s, [{ text: r[0], options: { bold: true, color: r[1], fontSize: 22, breakLine: true } }, { text: r[2], options: { fontSize: 13, color: C.muted } }],
      { x: 0.6, y, w: 1.7, h: 0.85, valign: "middle", font: HEAD, step: st });
    let cx = sx0;
    r[3].forEach((v, k) => {
      if (v <= 0) return;
      const w = v * pxh;
      box(s, cx, y + 0.08, w - 0.03, 0.7, { fill: seg[k][1], r: 0.04, rect: true, step: st });
      if (w > 0.55) T(s, v.toFixed(1), { x: cx, y: y + 0.08, w: w - 0.03, h: 0.7, size: 15, bold: true, color: k === 3 ? C.ink : C.white, align: "center", valign: "middle", step: st });
      cx += w;
    });
    T(s, `${r[4].toFixed(1)} h`, { x: cx + 0.15, y, w: 1.4, h: 0.85, size: 24, bold: true, valign: "middle", step: st });
  });
  const cc = [
    ["FaClock", "One training run", "SFT 5.5 min · DPO 35 min (after 5.1 h of sampling) · GRPO 55 min"],
    ["FaServer", "Hardware and money", "Lab RTX PRO 6000 (96 GB). GRPO on a rented H100: about $4 per run, $32 in total"],
    ["FaTachometerAlt", "Answering at scale", "0.2–0.4 s per question, batched: about 3–5 GPU-days per million questions"],
  ];
  for (let i = 0; i < 3; i++) {
    const x = 0.6 + i * 4.15;
    box(s, x, 5.65, 3.9, 1.2, { fill: C.light, step: 4 });
    await iconCircle(s, x + 0.18, 5.92, 0.62, C.ink, cc[i][0], 4);
    T(s, [{ text: cc[i][1], options: { bold: true, breakLine: true } }, { text: cc[i][2], options: { fontSize: 13 } }], { x: x + 0.92, y: 5.7, w: 2.9, h: 1.1, size: 15, valign: "middle", step: 4 });
  }
  pageNum(s, 13);
  s.addNotes(`CHANDRA · 40 s · 4 clicks
These are the real hours, everything needed to get the final models: making data, choosing settings, the three final runs, and testing.
CLICK – SFT: two hours in total.
CLICK – DPO: almost eleven hours, and half of that is sampling its answers before training.
CLICK – GRPO: about seven hours, on a rented H100 because it needs more memory and fresh answers at every step, about four dollars per run.
CLICK – One training run is minutes, but the whole method is hours. Answering is fast: a fifth to two fifths of a second per question, so a million questions would take about three to five GPU-days. Now the checks beyond the final number. Sai.`);

  // =====================================================================
  // 14. Arithmetic script
  s = newSlide();
  header(s, "CHECK 1 · ARITHMETIC SCRIPT", "A script recomputes every calculation the models write");
  // pipeline
  box(s, 0.6, 1.6, 3.3, 1.9, { fill: C.white, line: C.line, shadow: true, step: 1 });
  T(s, [{ text: "Model answer", options: { bold: true, color: C.muted, fontSize: 13, breakLine: true } },
    { text: "Dallas got 21 + 4 = 25.", options: { breakLine: true } }, { text: "Darla got 52 − 25 = 28." }], { x: 0.8, y: 1.7, w: 3.0, h: 1.7, size: 17, valign: "middle", step: 1 });
  arrowR(s, 4.0, 2.4, 0.4, C.soft, 1);
  await iconCircle(s, 4.55, 2.05, 0.9, C.ink, "FaSearch", 1);
  T(s, "finds each step", { x: 4.2, y: 3.0, w: 1.6, h: 0.35, size: 14, align: "center", step: 1 });
  arrowR(s, 5.85, 2.4, 0.4, C.soft, 1);
  await iconCircle(s, 6.4, 2.05, 0.9, C.ink, "FaCalculator", 1);
  T(s, "recomputes", { x: 6.05, y: 3.0, w: 1.6, h: 0.35, size: 14, align: "center", step: 1 });
  arrowR(s, 7.7, 2.4, 0.4, C.soft, 1);
  chip(s, 8.3, 1.75, 4.4, 0.65, "21 + 4 = 25   ✓", C.okT, C.ok, { step: 1, size: 18 });
  chip(s, 8.3, 2.6, 4.4, 0.65, "52 − 25 = 28   ✗  (should be 27)", C.badT, C.bad, { step: 1, size: 18 });
  T(s, "Illustration", { x: 0.6, y: 3.55, w: 3, h: 0.3, size: 12, color: C.muted, italic: true, step: 1 });
  // results
  T(s, "Answers with a wrong calculation (%)", { x: 0.6, y: 4.05, w: 6.5, h: 0.4, size: 18, bold: true, font: HEAD, step: 2 });
  hbars(s, { x: 0.6, y: 4.55, labelW: 1.3, barW: 4.6, barH: 0.5, rowH: 0.58, max: 5, rows: [
    { label: "Base model", value: 1.8, color: C.base, step: 2, lsize: 14 },
    { label: "SFT", value: 4.0, color: C.sft, step: 2 },
    { label: "DPO", value: 2.2, color: C.dpo, step: 2 },
    { label: "GRPO", value: 1.4, color: C.grpo, step: 2 },
  ] });
  box(s, 8.0, 4.15, 4.75, 1.3, { fill: C.amberT, step: 3 });
  T(s, [{ text: "97.5–98.7% of all steps are right", options: { bold: true, breakLine: true } }, { text: "for every model: mistakes are in the plan, not the arithmetic" }],
    { x: 8.2, y: 4.2, w: 4.4, h: 1.2, size: 16, valign: "middle", step: 3 });
  box(s, 8.0, 5.6, 4.75, 1.2, { fill: C.light, step: 4 });
  T(s, [{ text: "Tested first on teacher solutions", options: { bold: true, breakLine: true } }, { text: "finds 80.3% of steps, false alarm on 0.1%, catches 86.0% of planted errors" }],
    { x: 8.2, y: 5.62, w: 4.4, h: 1.16, size: 15, valign: "middle", step: 4 });
  caption(s, "All 3,793 test answers of each model. Mean of 3 runs.", 6.98);
  pageNum(s, 14);
  s.addNotes(`SAI · 40 s · 4 clicks
Our reward checks only the final number, so we built three checks of the reasoning. First, the arithmetic script.
CLICK – It reads an answer, finds every written calculation, recomputes it, and marks it right or wrong.
CLICK – SFT has the most answers with a wrong calculation, four percent; GRPO the fewest, one point four.
CLICK – But for every model about ninety-eight percent of single steps are right. So the errors are in the plan, like forgetting the fifty-two, not in the arithmetic.
CLICK – We tested the script first on the teacher solutions: it finds eighty percent of the steps and almost never raises a false alarm.`);

  // =====================================================================
  // 15. LLM judge
  s = newSlide();
  header(s, "CHECK 2 · LLM AS JUDGE", "An LLM judge grades every step of the reasoning");
  box(s, 0.6, 1.55, 2.6, 1.45, { fill: C.white, line: C.line, shadow: true, step: 1 });
  T(s, [{ text: "Any test answer", options: { bold: true, breakLine: true } }, { text: "from any model, any run", options: { fontSize: 13, color: C.muted } }], { x: 0.75, y: 1.6, w: 2.3, h: 1.35, size: 16, valign: "middle", align: "center", step: 1 });
  arrowR(s, 3.3, 2.12, 0.45, C.soft, 1);
  box(s, 3.85, 1.55, 4.3, 1.45, { fill: C.light, step: 1 });
  await iconCircle(s, 4.0, 1.8, 0.9, C.ink, "FaRobot", 1);
  T(s, [{ text: "Claude Haiku 5.5", options: { bold: true, breakLine: true } }, { text: "fixed rubric, checked step by step, blind to the model", options: { fontSize: 13 } }], { x: 5.05, y: 1.6, w: 3.0, h: 1.35, size: 17, valign: "middle", step: 1 });
  arrowR(s, 8.25, 2.12, 0.45, C.soft, 1);
  chip(s, 8.8, 1.55, 3.95, 0.43, "2 · fully valid", C.okT, C.ok, { step: 1, size: 15 });
  chip(s, 8.8, 2.06, 3.95, 0.43, "1 · partly correct", C.amberT, "9A6F00", { step: 1, size: 15 });
  chip(s, 8.8, 2.57, 3.95, 0.43, "0 · invalid", C.badT, C.bad, { step: 1, size: 15 });
  bars(s, { x: 0.45, y: 3.2, w: 8.4, h: 3.65, cats: ["GSM8K test", "SVAMP", "ASDiv", "All 3,793"], lsize: 11, gap: 45, step: 2,
    series: [
      { name: "Base model", values: [64.5, 72.0, 81.6, 74.9], color: C.base },
      { name: "SFT", values: [57.1, 61.1, 77.0, 68.8], color: C.sft },
      { name: "DPO", values: [66.9, 66.2, 79.4, 74.0], color: C.dpo },
      { name: "GRPO", values: [75.2, 75.3, 86.5, 81.7], color: C.grpo },
    ] });
  box(s, 9.1, 3.35, 3.65, 3.4, { fill: C.grpoT, step: 3 });
  T(s, [{ text: "81.7%", options: { fontSize: 34, bold: true, color: C.grpo, breakLine: true } },
    { text: "of GRPO answers have fully valid reasoning (base: 74.9%)", options: { breakLine: true } },
    { text: " ", options: { fontSize: 8, breakLine: true } },
    { text: "The reward only checked the final number, yet the reasoning improved too.", options: { bold: true } }],
    { x: 9.3, y: 3.45, w: 3.3, h: 3.2, size: 15, valign: "middle", step: 3 });
  caption(s, "Share of answers graded 2 (%). Every test answer of every run: 37,930 answers. Mean of 3 runs.", 6.98);
  pageNum(s, 15);
  s.addNotes(`CHANDRA · 40 s · 3 clicks
Second check: a model could reach the right number with bad reasoning.
CLICK – So an LLM judge, Claude Haiku five point five, read every test answer of every run, nearly thirty-eight thousand answers, without knowing which model wrote it. It grades each one: fully valid, partly correct, or invalid. We tuned its rubric on forty answers we graded ourselves, then froze it.
CLICK – The share of fully valid reasoning follows the solve rate: GRPO highest, SFT lowest.
CLICK – So GRPO's extra right answers come with valid reasoning, not shortcuts. But a judge is only useful if people agree with it. Ashrith.`);

  // =====================================================================
  // 16. Hand grading
  s = newSlide();
  header(s, "CHECK 3 · HAND GRADING", "We graded 300 answers by hand, blind");
  await iconCircle(s, 0.6, 1.65, 0.8, C.ink, "FaUserFriends", 1);
  T(s, [{ text: "Two of us grade each answer, blind", options: { bold: true, breakLine: true } }, { text: "the third settles the 36 disagreements", options: { color: C.muted } }],
    { x: 1.55, y: 1.6, w: 4.3, h: 0.9, size: 16, valign: "middle", step: 1 });
  const stat = [["88.0%", "two people agree", "κ = 0.77", C.ink], ["85.3%", "judge agrees with us", "κ = 0.71", C.grpo]];
  stat.forEach((t, i) => {
    const y = 2.75 + i * 1.65;
    box(s, 0.6, y, 5.2, 1.45, { fill: C.light, step: 1 + i });
    T(s, t[0], { x: 0.8, y, w: 2.3, h: 1.45, size: 36, bold: true, color: t[3], valign: "middle", step: 1 + i });
    T(s, [{ text: t[1], options: { bold: true, breakLine: true } }, { text: t[2], options: { color: C.muted } }], { x: 3.1, y, w: 2.6, h: 1.45, size: 16, valign: "middle", step: 1 + i });
  });
  T(s, "All 50 right answers of GRPO that we graded had valid reasoning.", { x: 0.6, y: 6.15, w: 5.3, h: 0.65, size: 15, bold: true, color: C.ok, step: 4 });
  // confusion matrix in row %
  const mx = 6.3, my = 1.95, cwM = 1.25, chM = 0.62;
  T(s, "Judge's grade, % of each human grade", { x: mx + 1.75, y: 1.5, w: 3.9, h: 0.4, size: 14, bold: true, align: "center", step: 3 });
  const cols = ["Invalid", "Partly", "Valid"];
  const rowsM = [["Invalid (57)", [96.5, 0.0, 3.5]], ["Partly (40)", [70.0, 25.0, 5.0]], ["Valid (203)", [1.0, 4.9, 94.1]]];
  cols.forEach((c, j) => T(s, c, { x: mx + 1.75 + j * cwM, y: my, w: cwM, h: 0.4, size: 14, bold: true, align: "center", step: 3 }));
  T(s, "Our grade", { x: mx, y: my, w: 1.7, h: 0.4, size: 13, bold: true, color: C.muted, step: 3 });
  rowsM.forEach((r, i) => {
    const y = my + 0.45 + i * (chM + 0.06);
    T(s, r[0], { x: mx, y, w: 1.7, h: chM, size: 14, bold: true, valign: "middle", step: 3 });
    r[1].forEach((v, j) => {
      const transp = Math.min(92, Math.max(8, Math.round(100 - v)));
      box(s, mx + 1.75 + j * cwM + 0.03, y, cwM - 0.06, chM, { fill: i === j ? C.grpo : C.bad, transp, r: 0.04, rect: true, step: 3 });
      T(s, v.toFixed(1), { x: mx + 1.75 + j * cwM, y, w: cwM, h: chM, size: 15, bold: true, color: v > 50 ? C.white : C.ink, align: "center", valign: "middle", step: 3 });
    });
  });
  // P/R/F1
  const ty = 4.62;
  const hdr = ["Judge vs us", "Precision", "Recall", "F1"];
  const prf = [["Fully valid", "97.9", "94.1", "96.0", true], ["Partly correct", "50.0", "25.0", "33.3", true], ["Invalid", "64.7", "96.5", "77.5", false], ["Macro average", "70.9", "71.9", "68.9", false]];
  hdr.forEach((h, j) => T(s, h, { x: mx + (j === 0 ? 0 : 1.75 + (j - 1) * cwM), y: ty, w: j === 0 ? 1.75 : cwM, h: 0.36, size: 13, bold: true, color: C.muted, align: j === 0 ? "left" : "center", step: 4 }));
  prf.forEach((r, i) => {
    const y = ty + 0.4 + i * 0.44;
    if (r[4]) box(s, mx - 0.08, y, 5.65, 0.4, { fill: i === 0 ? C.okT : C.amberT, r: 0.05, step: 4 });
    for (let j = 0; j < 4; j++) T(s, r[j], { x: mx + (j === 0 ? 0 : 1.75 + (j - 1) * cwM), y, w: j === 0 ? 1.75 : cwM, h: 0.4, size: 14, bold: j === 0 || r[4], align: j === 0 ? "left" : "center", valign: "middle", step: 4 });
  });
  caption(s, "300 answers (base, SFT, DPO, GRPO), graded 0 / 1 / 2 by two of us without knowing the model.", 6.98);
  pageNum(s, 16);
  s.addNotes(`ASHRITH · 45 s · 4 clicks
CLICK – We graded three hundred answers by hand, blind to the model. Two of us graded each one and agreed on eighty-eight percent; the third person settled the rest.
CLICK – Then we compared the judge with our final grades: eighty-five percent agreement.
CLICK – The confusion matrix, as percentages of our grade: when we said valid, the judge said valid ninety-four percent of the time. When we said partly correct, the judge usually said invalid. It is stricter than we are on the middle class.
CLICK – Per class: on fully valid, the class we report, precision ninety-eight and recall ninety-four. Partly correct is its weak class, F1 thirty-three, which is why we only report the fully valid share. And all fifty GRPO right answers we graded had valid reasoning.`);

  // =====================================================================
  // 17. Bonus experiments
  s = newSlide();
  header(s, "BONUS", "We also combined the methods");
  hbars(s, { x: 0.6, y: 1.55, labelW: 3.0, barW: 3.3, barH: 0.62, rowH: 0.75, max: 100, noteW: 4.9, rows: [
    { label: "Base model", value: 75.3, color: C.base, note: "Starting point" },
    { label: "GRPO", sub: "3 runs", value: 84.0, color: C.grpo, note: "Our best method" },
    { label: "GRPO after SFT", sub: "1 run", value: 82.4, color: C.grpoL, step: 1, note: "Keeps SFT's format, but stopped ending its answers: 1-hour test runs" },
    { label: "SFT on its own right answers", sub: "3 runs", value: 77.2, color: C.sft, step: 2, lsize: 14, note: "The SFT version that beats the base model" },
    { label: "DPO, 3× pairs + extra term", sub: "3 runs", value: 77.4, color: C.dpo, step: 3, lsize: 14, note: "Small gain over plain DPO (76.7)" },
    { label: "DPO with fresh pairs", sub: "1 run", value: 75.7, color: C.dpoL, step: 4, note: "Better on SVAMP and ASDiv, worse on GSM8K" },
    { label: "DPO after SFT", sub: "1 run", value: 75.6, color: C.dpoL, step: 5, note: "No gain over its starting SFT model (77.4)" },
  ] });
  caption(s, "Exact-match solve rate (%), all 3,793 test questions. One-run results are first signals, not final results.", 6.98);
  pageNum(s, 17);
  s.addNotes(`ASHRITH · 35 s · 5 clicks
After the main study we tried combinations.
CLICK – GRPO starting from SFT: eighty-two point four, not better than GRPO alone, and it stopped ending its answers, so testing took an hour.
CLICK – SFT on the model's own right answers, which Sai showed: the SFT version that works.
CLICK – DPO with three times more pairs: a small gain.
CLICK – DPO with fresh pairs, and
CLICK – DPO started from SFT: no gain. The one-run results are first signals. Sai concludes.`);

  // =====================================================================
  // 18. Conclusion
  s = newSlide(C.navy);
  T(s, "CONCLUSION", { x: 0.6, y: 0.32, w: 6, h: 0.3, size: 13, bold: true, color: "A9B4C8", cs: 1.5 });
  T(s, "Learning from its own scored answers worked best", { x: 0.6, y: 0.62, w: 12.1, h: 0.75, size: 30, bold: true, font: HEAD, color: C.white });
  const cl = [
    ["SFT", "8FB0F5", "75.3 → 72.1", "Copying memorised solutions taught format, not math. Its own right answers: 77.2."],
    ["DPO", "F5AA6E", "75.3 → 76.7", "A small gain. Most of its time goes into pairs that are made once."],
    ["GRPO", "B39BF2", "75.3 → 84.0", "Best on every test set, with valid reasoning. The right-or-wrong score is the cause."],
  ];
  cl.forEach((c, i) => {
    const x = 0.6 + i * 4.15, st = i + 1;
    box(s, x, 1.65, 3.9, 2.55, { fill: C.navy2, step: st });
    T(s, c[0], { x: x + 0.25, y: 1.8, w: 3.4, h: 0.5, size: 24, bold: true, font: HEAD, color: c[1], step: st });
    T(s, c[2], { x: x + 0.25, y: 2.3, w: 3.4, h: 0.55, size: 26, bold: true, color: C.white, step: st });
    T(s, c[3], { x: x + 0.25, y: 2.95, w: 3.45, h: 1.15, size: 15, color: "D5DBE6", step: st });
  });
  T(s, "How to improve", { x: 0.6, y: 4.45, w: 6, h: 0.45, size: 20, bold: true, font: HEAD, color: C.white, step: 4 });
  const imp = [
    ["FaDatabase", "Train on questions the model has not memorised"],
    ["FaSyncAlt", "New DPO pairs every round, with a fast sampler"],
    ["FaLayerGroup", "Harder questions for GRPO, so groups are not all right"],
    ["FaFlask", "More runs for the 1-run tests; a larger model"],
  ];
  for (let i = 0; i < 4; i++) {
    const x = 0.6 + i * 3.1;
    box(s, x, 5.0, 2.9, 1.35, { fill: C.navy2, step: 4 });
    await iconCircle(s, x + 0.18, 5.35, 0.62, C.grpo, imp[i][0], 4);
    T(s, imp[i][1], { x: x + 0.92, y: 5.05, w: 1.9, h: 1.25, size: 14, color: C.white, valign: "middle", step: 4 });
  }
  T(s, "Limits: one model size (1.5B). About 13 of 100 graded wrong answers had a faulty question or gold answer.", { x: 0.6, y: 6.55, w: 12, h: 0.35, size: 13, color: "A9B4C8", step: 4 });
  pageNum(s, 18, true);
  s.addNotes(`SAI · 40 s · 4 clicks
To conclude.
CLICK – SFT on memorised solutions taught the format, not the math; on its own right answers it did help.
CLICK – DPO gave a small gain, and most of its cost is making pairs once.
CLICK – GRPO, learning from its own fresh answers with a right-or-wrong score, raised the solve rate from seventy-five to eighty-four percent with valid reasoning, and the coin-flip control shows the score is the cause.
CLICK – To improve: train on questions the model has not memorised, renew the DPO pairs every round with a fast sampler, give GRPO harder questions, and repeat the one-run tests. Our limits: one model size, and some faulty questions in the test sets. Thank you.`);

  // =====================================================================
  // 19. Thank you
  s = newSlide(C.navy);
  T(s, "Thank you", { x: 0.7, y: 2.3, w: 12, h: 1.1, size: 54, bold: true, font: HEAD, color: C.white });
  T(s, "Questions?", { x: 0.7, y: 3.45, w: 12, h: 0.6, size: 26, color: "C9D1DF" });
  T(s, "Team 11 · Chandra Rup Daka · Ashrith Vadde · Sai Shreya Reddy Pasam", { x: 0.7, y: 6.6, w: 12, h: 0.4, size: 15, color: "A9B4C8" });
  s.addNotes("Questions. Backup slides follow: per-test-set table and the Instruct-model study.");

  // =====================================================================
  // 20. Backup table
  s = newSlide();
  header(s, "BACKUP", "Solve rate on each test set");
  const tb = [
    ["Exact-match solve rate (%)", "GSM8K test (1,319)", "SVAMP (300)", "ASDiv (2,174)", "All (3,793)"],
    ["Base model", "64.8", "76.3", "81.5", "75.3"],
    ["SFT, teacher solutions", "61.0", "66.0", "79.6", "72.1"],
    ["SFT, own right answers", "67.9", "78.3", "82.8", "77.2"],
    ["DPO", "70.2", "72.1", "81.2", "76.7"],
    ["GRPO", "77.8", "81.3", "88.2", "84.0"],
    ["GRPO, coin-flip score (1 run)", "67.8", "73.0", "82.9", "76.9"],
  ];
  s.addTable(tb.map((r, i) => r.map((c, j) => ({
    text: c, options: {
      bold: i === 0 || i === 5 || j === 0, color: i === 5 ? C.grpo : C.ink, fill: { color: i === 0 ? C.light : (i === 5 ? C.grpoT : C.white) },
      align: j === 0 ? "left" : "center", fontSize: 16, fontFace: BODY, valign: "middle",
    },
  }))), { x: 0.6, y: 1.7, w: 12.1, colW: [4.1, 2.0, 2.0, 2.0, 2.0], rowH: 0.62, border: { type: "solid", color: C.line, pt: 1 }, objectName: nm() });
  caption(s, "Mean of 3 runs unless marked. Exact McNemar test vs base: GRPO significant on GSM8K and ASDiv in all 3 runs, on SVAMP in 1 of 3.", 6.6);
  pageNum(s, 20);
  s.addNotes("Only if asked. ASDiv has the most weight in the combined number (2,174 of 3,793 questions); this table shows each set alone.");

  // =====================================================================
  // 21. Backup: instruct model
  s = newSlide();
  header(s, "BACKUP", "The proposal's Instruct model had little left to learn");
  bars(s, { x: 0.45, y: 1.5, w: 7.2, h: 5.2, cats: ["Qwen2.5-1.5B-Instruct (proposal)", "Qwen2.5-1.5B base (main study)"],
    series: [
      { name: "Before training", values: [70.1, 64.8], color: C.base },
      { name: "After GRPO", values: [72.9, 77.8], color: C.grpo },
    ] });
  box(s, 8.0, 1.8, 4.75, 3.0, { fill: C.light });
  T(s, [
    { text: "Why we switched", options: { bold: true, fontSize: 20, breakLine: true } },
    { text: " ", options: { fontSize: 8, breakLine: true } },
    { text: "Qwen's technical report: the Instruct model was already post-trained with SFT, DPO and GRPO.", options: { breakLine: true } },
    { text: " ", options: { fontSize: 8, breakLine: true } },
    { text: "We ran the full study on it first; almost nothing moved. The order of the methods is the same on both models." },
  ], { x: 8.25, y: 1.95, w: 4.3, h: 2.75, size: 16, valign: "top" });
  caption(s, "GSM8K test, exact-match solve rate (%), mean of 3 runs.", 6.98);
  pageNum(s, 21);
  s.addNotes("Only if asked. The Instruct study used an earlier prompt and decoding setup, so compare within each model, not across.");

  await pres.writeFile({ fileName: "./deck_raw.pptx" });
  fs.writeFileSync("./anim.json", JSON.stringify(ANIM));
  console.log("slides", ANIM.length, "anim steps", ANIM.map((a) => a.length).join(","));
})();
