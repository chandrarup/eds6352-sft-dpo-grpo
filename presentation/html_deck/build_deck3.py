"""Team 11 deck, version 3: the flow of presentation/README.md (reference deck), fewer clicks, one color per method.
Writes scratchpad/deck3/project (Slides artifact files) and deck3/sheet*.html (local previews)."""
import io
import json
import pathlib

ROOT = pathlib.Path(__file__).parent / "deck3"
P = ROOT / "project"
(P / "slides").mkdir(parents=True, exist_ok=True)

# one color per meaning, everywhere
C = dict(navy="#14213D", ink="#1C2540", mute="#566078", line="#DDE1EA", panel="#F2F4F8",
         base="#8D99AE", sft="#3B6FD8", sft2="#A9C0F2", dpo="#E37B2C", dpo2="#F4C29B", grpo="#7A4FD0", grpo2="#C9B6F0",
         right="#2E9E57", wrong="#D9473F", warn="#D9A21B")

CSS = f"""
body {{ font-family: 'Inter', Arial, sans-serif; color: {C['ink']}; }}
section {{ background: #FCFCFD; color: {C['ink']}; font-family: 'Inter', Arial, sans-serif; padding: 60px 96px 104px;
  display: flex; flex-direction: column; gap: 26px; counter-increment: page; }}
section::after {{ content: counter(page); position: absolute; right: 56px; bottom: 36px; font-size: 32px; font-weight: 700; color: {C['mute']}; }}
h1, h2, h3 {{ font-family: 'Space Grotesk', Arial, sans-serif; color: {C['navy']}; }}
h1 {{ font-size: 92px; font-weight: 700; line-height: 1.08; letter-spacing: -1px; }}
h2 {{ font-size: 58px; font-weight: 700; line-height: 1.1; letter-spacing: -0.5px; }}
.head {{ display: flex; flex-direction: column; gap: 6px; }}
.eyebrow {{ font-size: 26px; font-weight: 700; letter-spacing: 3px; text-transform: uppercase; color: {C['mute']}; }}
.e-sft {{ color: #2F5FC4; }} .e-dpo {{ color: #B4570F; }} .e-grpo {{ color: #6A3FC0; }}
.c-sft {{ color: #2F5FC4; }} .c-dpo {{ color: #B4570F; }} .c-grpo {{ color: #6A3FC0; }} .c-base {{ color: {C['mute']}; }}
.c-right {{ color: #23804A; }} .c-wrong {{ color: #C0392B; }}
.lead {{ font-size: 38px; line-height: 1.28; }}
.txt {{ font-size: 34px; line-height: 1.3; }}
.small {{ font-size: 26px; line-height: 1.3; color: {C['mute']}; }}
.b {{ font-weight: 700; }}
.row {{ display: flex; gap: 28px; }}
.col {{ display: flex; flex-direction: column; gap: 20px; }}
.grow {{ flex: 1; }}
.src {{ position: absolute; left: 96px; bottom: 40px; width: 1500px; font-size: 24px; color: {C['mute']}; }}

/* icon circles */
.ic {{ width: 88px; height: 88px; border-radius: 44px; display: flex; align-items: center; justify-content: center; flex: none; }}
.ic x-icon {{ width: 48px; height: 48px; color: #FFFFFF; }}
.bg-navy {{ background: {C['navy']}; }} .bg-base {{ background: {C['base']}; }} .bg-sft {{ background: {C['sft']}; }}
.bg-dpo {{ background: {C['dpo']}; }} .bg-grpo {{ background: {C['grpo']}; }} .bg-right {{ background: {C['right']}; }}
.bg-wrong {{ background: {C['wrong']}; }} .bg-warn {{ background: {C['warn']}; }}

/* cards */
.card {{ background: {C['panel']}; border-radius: 20px; padding: 28px 32px; display: flex; gap: 22px; align-items: center; }}
.ct {{ font-size: 34px; font-weight: 700; line-height: 1.25; }}
.cx {{ font-size: 31px; line-height: 1.3; }}
.t-sft {{ background: #E9EFFC; }} .t-dpo {{ background: #FDF0E5; }} .t-grpo {{ background: #F1EBFB; }}
.t-right {{ background: #E3F3E8; }} .t-wrong {{ background: #FBE6E4; }} .t-warn {{ background: #FBF3DC; }}

/* method steps */
.steps {{ display: grid; gap: 26px; flex: 1; }}
.step {{ display: flex; flex-direction: column; gap: 14px; }}
.sh {{ display: flex; align-items: center; gap: 16px; }}
.num {{ width: 58px; height: 58px; border-radius: 29px; color: #FFFFFF; font-size: 32px; font-weight: 700; display: flex; align-items: center; justify-content: center; flex: none; }}
.sl {{ font-family: 'Space Grotesk', Arial, sans-serif; font-size: 40px; font-weight: 700; color: {C['navy']}; }}
.box {{ background: #FFFFFF; border: 3px solid {C['line']}; border-radius: 18px; padding: 26px 28px; display: flex; flex-direction: column; justify-content: center; gap: 16px; flex: 1; }}
.bx {{ font-size: 37px; line-height: 1.35; }}
.ana {{ border-radius: 18px; padding: 20px 22px; display: flex; gap: 16px; align-items: center; }}
.ana .ic {{ width: 72px; height: 72px; border-radius: 36px; }}
.ana .ic x-icon {{ width: 36px; height: 36px; }}
.ana p {{ font-size: 31px; line-height: 1.28; }}
.catch {{ background: #FBF3DC; border-radius: 18px; padding: 20px 30px; display: flex; gap: 20px; align-items: center; }}
.catch .ic {{ width: 60px; height: 60px; border-radius: 30px; }}
.catch .ic x-icon {{ width: 34px; height: 34px; }}
.catch p {{ font-size: 36px; font-weight: 700; }}
.chips {{ display: grid; grid-template-columns: 1fr 1fr 1fr 1fr; gap: 10px; }}
.chip {{ border-radius: 12px; padding: 12px 0; text-align: center; font-size: 42px; font-weight: 700; background: {C['panel']}; color: {C['navy']}; }}
.ch-r {{ background: #E3F3E8; color: #23804A; }} .ch-w {{ background: #FBE6E4; color: #C0392B; }}
.pill {{ border-radius: 12px; padding: 14px 18px; font-size: 32px; font-weight: 700; line-height: 1.3; }}

/* answers */
.q {{ background: {C['panel']}; border-radius: 18px; padding: 22px 30px; display: flex; gap: 22px; align-items: center; }}
.q p {{ font-size: 40px; font-weight: 700; line-height: 1.3; }}
.ans {{ background: #FFFFFF; border: 4px solid {C['base']}; border-radius: 22px; padding: 30px 36px; display: flex; flex-direction: column; gap: 20px; flex: 1; }}
.ans-h {{ display: flex; gap: 18px; align-items: center; }}
.ans-h p {{ font-size: 38px; font-weight: 700; }}
.ans .ln {{ font-size: 50px; line-height: 1.4; }}
.verdict {{ display: flex; gap: 16px; }}

/* bar charts: bars start at zero, value on each bar */
.legend {{ display: flex; gap: 28px; align-items: center; }}
.lg {{ display: flex; gap: 10px; align-items: center; }}
.sw {{ width: 26px; height: 26px; border-radius: 5px; }}
.lg p {{ font-size: 28px; }}
.gchart {{ display: flex; gap: 34px; align-items: flex-end; border-bottom: 3px solid {C['line']}; }}
.grp {{ display: flex; gap: 6px; align-items: flex-end; }}
.bc {{ display: flex; flex-direction: column; align-items: center; gap: 4px; }}
.bv {{ font-size: 28px; font-weight: 700; color: {C['navy']}; }}
.bar {{ border-radius: 6px 6px 0 0; }}
.cats {{ display: flex; gap: 34px; }}
.cat {{ font-size: 30px; font-weight: 700; text-align: center; color: {C['navy']}; }}
.hrow {{ display: flex; align-items: center; gap: 18px; }}
.hl {{ display: flex; flex-direction: column; flex: none; }}
.hl p {{ font-size: 31px; line-height: 1.2; }}
.hl .small {{ font-size: 24px; }}
.htrack {{ display: flex; align-items: center; gap: 12px; flex: none; }}
.hbar {{ height: 60px; border-radius: 8px; }}
.hv {{ font-size: 33px; font-weight: 700; }}

/* tables made of cells */
.grid {{ display: grid; gap: 8px; }}
.cell {{ font-size: 31px; padding: 16px 18px; border-radius: 10px; background: {C['panel']}; }}
.cell-h {{ font-size: 28px; padding: 6px 16px; color: {C['mute']}; font-weight: 700; }}
.ctr {{ text-align: center; }}
.hi {{ background: {C['navy']}; color: #FFFFFF; font-weight: 700; }}
.hi2 {{ background: #FBE6E4; color: #C0392B; font-weight: 700; }}

/* dark slides */
.dark {{ background: {C['navy']}; color: #F2F4F8; }}
.dark h1, .dark h2 {{ color: #FFFFFF; }}
.dark .eyebrow {{ color: #B9C2D6; }}
.dark::after {{ color: #B9C2D6; }}
.dcard {{ background: #22304F; border-radius: 20px; padding: 24px 28px; display: flex; flex-direction: column; gap: 10px; }}
.dk-sft {{ color: #9DB8F5; }} .dk-dpo {{ color: #F4B07A; }} .dk-grpo {{ color: #BCA4F5; }}

/* method slides: plain explanation on top, worked example below (one click per box) */
.how {{ display: grid; gap: 22px; }}
.hw {{ border-radius: 18px; padding: 22px 24px; display: flex; gap: 18px; align-items: center; }}
.hw .ic {{ width: 72px; height: 72px; border-radius: 36px; }}
.hw .ic x-icon {{ width: 38px; height: 38px; }}
.hw .ct {{ font-size: 33px; }}
.hw .cx {{ font-size: 28px; font-style: italic; }}
.exhead {{ font-size: 26px; font-weight: 700; letter-spacing: 3px; text-transform: uppercase; color: {C['mute']}; border-top: 3px solid {C['line']}; padding-top: 14px; }}
.exrow {{ display: grid; gap: 24px; flex: 1; }}
.exb {{ background: #FFFFFF; border: 3px solid {C['line']}; border-radius: 18px; padding: 22px 26px; display: flex; flex-direction: column; gap: 14px; }}
.exl {{ font-size: 26px; font-weight: 700; letter-spacing: 2px; text-transform: uppercase; }}
.cunit {{ font-size: 28px; font-weight: 700; color: {C['mute']}; }}

/* cover: handwriting strip at the very top, repeats every 12 s */
.cover {{ padding: 40px 96px 104px; gap: 0; }}
.strip {{ display: flex; align-items: flex-end; gap: 30px; border-bottom: 3px solid {C['line']}; padding-bottom: 14px; }}
.cgrp {{ display: flex; flex-direction: column; }}
.lab {{ font-size: 24px; font-weight: 700; letter-spacing: 2px; color: {C['mute']}; }}
.hand {{ font-family: 'Caveat', 'Segoe Print', cursive; font-size: 50px; font-weight: 700; line-height: 1.05; white-space: nowrap; }}
.hsteps {{ display: flex; gap: 34px; }}
.struck {{ position: relative; width: 215px; height: 54px; }}
.strike {{ position: absolute; left: 0; top: 27px; width: 215px; height: 5px; background: {C['wrong']}; border-radius: 3px; }}
.cv {{ animation-duration: 12s; animation-timing-function: linear; animation-iteration-count: infinite; }}
@keyframes cv1 {{ 0%, 2% {{ opacity: 0; }} 6%, 92% {{ opacity: 1; }} 97%, 100% {{ opacity: 0; }} }}
@keyframes cv2 {{ 0%, 14% {{ opacity: 0; }} 18%, 92% {{ opacity: 1; }} 97%, 100% {{ opacity: 0; }} }}
@keyframes cv3 {{ 0%, 23% {{ opacity: 0; }} 27%, 92% {{ opacity: 1; }} 97%, 100% {{ opacity: 0; }} }}
@keyframes cv4 {{ 0%, 29% {{ opacity: 0; }} 33%, 92% {{ opacity: 1; }} 97%, 100% {{ opacity: 0; }} }}
@keyframes cv5 {{ 0%, 37% {{ opacity: 0; }} 41%, 92% {{ opacity: 1; }} 97%, 100% {{ opacity: 0; }} }}
@keyframes cv6 {{ 0%, 45% {{ opacity: 0; }} 49%, 92% {{ opacity: 1; }} 97%, 100% {{ opacity: 0; }} }}
.k1 {{ animation-name: cv1; }} .k2 {{ animation-name: cv2; }} .k3 {{ animation-name: cv3; }}
.k4 {{ animation-name: cv4; }} .k5 {{ animation-name: cv5; }} .k6 {{ animation-name: cv6; }}
.covermain {{ flex: 1; display: flex; flex-direction: column; justify-content: center; gap: 30px; }}
.tnum {{ font-family: 'Space Grotesk', Arial, sans-serif; font-size: 52px; font-weight: 700; color: {C['navy']}; }}
.team {{ font-size: 38px; line-height: 1.4; color: {C['ink']}; }}

/* click steps */
.fragment {{ opacity: 0; transition: opacity 0.4s ease; }}
.fragment.visible {{ opacity: 1; }}
@keyframes fadeup {{ from {{ opacity: 0; transform: translateY(18px); }} }}
.arrive {{ animation: fadeup 0.5s both; animation-delay: calc(var(--i) * 180ms); }}
"""


def head(eye, title, cls=""):
    return f'<div class="head"><p class="eyebrow {cls}">{eye}</p><h2>{title}</h2></div>'


def icon(name, bg):
    return f'<div class="ic bg-{bg}"><x-icon name="{name}"></x-icon></div>'


def legend(items):
    return '<div class="legend">' + "".join(f'<div class="lg"><div class="sw" style="background:{c}"></div><p>{n}</p></div>' for n, c in items) + "</div>"


def gchart(cats, series, k=6.3, bw=62, unit="Exact-match solve rate (%)"):
    """cats: list of names; series: list of (name, color, [values per cat])"""
    gw = len(series) * bw + (len(series) - 1) * 6
    out = [f'<p class="cunit">{unit}</p>', legend([(n, c) for n, c, _ in series]), '<div class="gchart">']
    for ci in range(len(cats)):
        out.append('<div class="grp">')
        for n, c, vals in series:
            v = vals[ci]
            out.append(f'<div class="bc" style="width:{bw}px"><p class="bv">{v:.1f}</p><div class="bar" style="width:{bw}px; height:{round(v * k)}px; background:{c}"></div></div>')
        out.append("</div>")
    out.append('</div><div class="cats">')
    out += [f'<p class="cat" style="width:{gw}px">{c}</p>' for c in cats]
    out.append("</div>")
    return "\n".join(out)


def hbars(rows, lw=380, k=6.0, note_w=0, track=None):
    """rows: (label, sub, value, color, note)"""
    out = []
    for lab, sub, v, col, note in rows:
        sub_html = f'<p class="small">{sub}</p>' if sub else ""
        note_html = f'<p class="cx" style="width:{note_w}px; color:{C["mute"]}">{note}</p>' if note_w else ""
        out.append(f'<div class="hrow"><div class="hl" style="width:{lw}px"><p>{lab}</p>{sub_html}</div>'
                   f'<div class="htrack" style="width:{track or round(100 * k) + 100}px"><div class="hbar" style="width:{round(v * k)}px; background:{col}"></div>'
                   f'<p class="hv">{v:.1f}</p></div>{note_html}</div>')
    return "\n".join(out)


def step(n, color, label, box, ana_icon, ana_text, tint, frag=False):
    f = " fragment" if frag else ""
    return (f'<div class="step{f}"><div class="sh"><div class="num bg-{color}">{n}</div><p class="sl">{label}</p></div>'
            f'<div class="box">{box}</div>'
            f'<div class="ana t-{tint}">{icon(ana_icon, color)}<p>{ana_text}</p></div></div>')


def how(n, color, ic, title, ana):
    """one plain-language step of a method (always visible), with a classroom analogy under it"""
    return (f'<div class="hw t-{color}">{icon(ic, color)}<div class="col" style="gap:6px">'
            f'<p class="ct">{n}. {title}</p><p class="cx c-{color}">{ana}</p></div></div>')


def ex(label, color, body):
    """one box of the worked example (appears on a click)"""
    return f'<div class="exb fragment"><p class="exl c-{color}">{label}</p>{body}</div>'


S = {}
TEAM = "Chandra Rup Daka<br>Ashrith Vadde<br>Sai Shreya Reddy Pasam"

S["cover"] = f"""<section id="cover" class="cover" data-transition="fade">
<div class="strip">
<div class="cgrp"><p class="lab cv k1">BASE MODEL</p>
<div class="struck"><p class="hand c-wrong cv k1">25 − 21 = 4</p><div class="strike cv k2"></div></div></div>
<p class="hand cv k3" style="color:{C['mute']}">→</p>
<div class="cgrp"><p class="lab cv k3">AFTER TRAINING</p>
<div class="hsteps"><p class="hand c-grpo cv k4">21 + 4 = 25</p><p class="hand c-grpo cv k5">52 − 25 = 27</p><p class="hand c-right cv k6">Answer: 27 ✓</p></div></div>
</div>
<div class="covermain">
<p class="eyebrow">EDS 6352 Natural Language Processing · Fall 2026</p>
<h1 style="font-size:88px">Comparing <span class="c-sft">SFT</span>, <span class="c-dpo">DPO</span>, and <span class="c-grpo">GRPO</span><br>for Mathematical Reasoning</h1>
<p class="tnum">Team 11</p>
</div>
<p class="team">{TEAM}</p>
<aside>CHANDRA, 20 seconds. Good morning. We are Team 11. Look at the top of the slide: one grade-school math question. The model before training gets it wrong. After training it writes the right steps and gets it right. Our project asks which training method does this best for a small model. We compare three: SFT, DPO and GRPO. One change from our proposal: we used the base version of Qwen2.5-1.5B, not the Instruct version. A backup slide explains why.</aside>
</section>"""

S["problem"] = f"""<section id="problem" data-transition="fade">
{head("The problem", "Same question, before and after training")}
<div class="q">{icon("Chat", "navy")}<p style="font-size:46px">Mazie gives 52 marbles to twins Dallas and Darla. Dallas has 21 left after he dropped 4. How many did Darla get?</p></div>
<div class="row" style="gap:36px; align-items:stretch; flex:1">
<div class="ans fragment"><div class="ans-h">{icon("Settings", "base")}<p>Base model, no training</p></div>
<p class="ln">21 + 4 = 25<br>25 − 21 = 4</p><div class="grow"></div>
<div class="verdict"><p class="pill t-wrong c-wrong">Answer: 4 ✗</p><p class="pill" style="background:{C['wrong']}; color:#FFFFFF">Never used the 52</p></div></div>
<div class="ans fragment" style="border-color:{C['grpo']}"><div class="ans-h">{icon("GraduationCap", "grpo")}<p>Same model after GRPO training</p></div>
<p class="ln">1. Mazie starts with 52.<br>2. Dallas got 21 + 4 = 25.<br>3. Darla got 52 − 25 = 27.</p><div class="grow"></div>
<div class="verdict"><p class="pill t-right c-right">Answer: 27 ✓</p></div></div>
</div>
<aside>CHANDRA, 40 seconds. Two clicks. Here is a real test question; let the audience read it. Mazie gives fifty-two marbles to twins. Dallas has twenty-one left after he dropped four. How many did Darla get? CLICK. Here is our model before any training. Twenty-one plus four is twenty-five: correct, that is what Dallas got. Then it takes twenty-five minus twenty-one and answers four. It never used the fifty-two. CLICK. The same model after GRPO training starts from the fifty-two, finds Dallas's twenty-five, and gets twenty-seven. So training can repair this kind of error. Our question is which training method does it best, and why. Sai explains the data.</aside>
</section>"""

S["data"] = f"""<section id="data" data-transition="fade">
{head("Data and metric", "Train on GSM8K, test on 3,793 questions")}
<div class="row" style="gap:70px; flex:1; align-items:center">
<div class="col grow" style="gap:20px">
<p class="sl">Training data</p>
<p class="txt" style="color:{C['mute']}">GSM8K train: 7,473 grade-school word problems, each with a worked solution</p>
<div class="row" style="gap:6px"><div style="width:690px; height:150px; border-radius:12px; background:{C['navy']}; display:flex; flex-direction:column; align-items:center; justify-content:center"><p class="lead b" style="color:#FFFFFF">6,725</p><p class="small" style="color:#D5DBE8">training (90%)</p></div>
<div style="width:110px; height:150px; border-radius:12px; background:{C['base']}; display:flex; align-items:center; justify-content:center"><p class="txt b" style="color:#FFFFFF">748</p></div></div>
<p class="small">748 validation (10%): used only to choose settings, never reported</p>
</div>
<div class="col grow" style="gap:22px">
<p class="sl">Test data: never used for training</p>
<div class="hrow"><div class="hl" style="width:260px"><p class="b">GSM8K test</p><p class="small">same source</p></div><div class="hbar" style="width:{round(1319 * 0.24)}px; background:#45557A"></div><p class="hv">1,319</p></div>
<div class="hrow"><div class="hl" style="width:260px"><p class="b">SVAMP</p><p class="small">other source</p></div><div class="hbar" style="width:{round(300 * 0.24)}px; background:#45557A"></div><p class="hv">300</p></div>
<div class="hrow"><div class="hl" style="width:260px"><p class="b">ASDiv</p><p class="small">other source</p></div><div class="hbar" style="width:{round(2174 * 0.24)}px; background:#45557A"></div><p class="hv">2,174</p></div>
<p class="lead"><b>= 3,793</b> test questions</p>
</div>
</div>
<div class="row">
<div class="card grow">{icon("Verified", "navy")}<div><p class="ct">Metric: exact-match solve rate</p><p class="cx">Each question: final number = gold answer → 1, else 0. Solve rate = % of 1s.</p></div></div>
<div class="card grow">{icon("Database", "navy")}<div><p class="ct">Model: Qwen2.5-1.5B (base)</p><p class="cx">Each method trained 3 times (seeds 1–3)</p></div></div>
</div>
<aside>SAI, 40 seconds. Our training data is GSM8K, about seventy-five hundred grade-school word problems with worked solutions. We kept ninety percent for training, six thousand seven hundred twenty-five questions. The other ten percent, seven hundred forty-eight, we used only to choose settings, and we never report them. We test on three sets that were never used for training: the GSM8K test set, and two sets from other sources, SVAMP and ASDiv. Together, three thousand seven hundred ninety-three questions. Our metric is the exact-match solve rate. For each question we take the last number in the answer and compare it with the gold answer: equal is one, not equal is zero. The solve rate is the percentage of ones. The model is Qwen two point five, one and a half billion parameters, base version, and we trained each method three times.</aside>
</section>"""

ZOO = "A zoo has 21 penguins and twice as many polar bears. How many animals in total?"
S["sft-how"] = f"""<section id="sft-how" data-transition="fade">
{head("Method 1 · SFT (supervised fine-tuning)", "SFT: the model learns to copy a worked solution", "e-sft")}
<div class="how" style="grid-template-columns:1fr 1fr 1fr">
{how(1, "sft", "Book", "Take a training question", "A practice problem in the textbook")}
{how(2, "sft", "Key", "Show its reference solution", "The worked answer at the back of the book")}
{how(3, "sft", "GraduationCap", "Train the model to write it", "The student copies until the answer matches")}
</div>
<p class="exhead">Example</p>
<div class="exrow" style="grid-template-columns:1fr 1fr 1fr">
{ex("Question", "sft", f'<p class="bx">{ZOO}</p>')}
{ex("Reference solution", "sft", '<p class="bx">21 × 2 = 42 polar bears<br>21 + 42 = 63 animals<br><b class="c-sft">#### 63</b></p>')}
{ex("Training, word by word", "sft", '<p class="bx">Model writes:<br><b class="c-wrong">21 + 63 = 84 ✗</b></p><p class="bx c-sft">↓ pushed toward the reference</p><p class="bx">After:<br><b class="c-right">21 + 42 = 63 ✓</b></p>')}
</div>
<aside>SAI, 45 seconds. Three clicks. The first method is supervised fine-tuning, SFT. It has three steps, like a student with a textbook. Take a practice problem. Look at the worked answer at the back of the book. Copy it until your answer matches. In our case the worked answer is the reference solution that comes with each GSM8K question. Now an example. CLICK. A training question: a zoo has twenty-one penguins and twice as many polar bears; how many animals? CLICK. Its reference solution from the dataset. CLICK. The model writes its own answer, here eighty-four, which is wrong. Training compares it with the reference word by word and pushes the model toward it. We do this for all six thousand seven hundred training questions. (The answer 84 is a real base-model answer; the “after” line is an illustration.)</aside>
</section>"""

S["sft-res"] = f"""<section id="sft-res" data-transition="fade">
{head("SFT results", "SFT hurt with reference solutions, helped with its own answers", "e-sft")}
<div class="row" style="gap:44px; align-items:flex-end">
<div class="col" style="gap:14px">
{gchart(["GSM8K test", "SVAMP", "ASDiv", "All 3,793"], [("Base model", C['base'], [64.8, 76.3, 81.5, 75.3]), ("SFT on reference solutions", C['sft2'], [61.0, 66.0, 79.6, 72.1]), ("SFT on its own right answers", C['sft'], [67.9, 78.3, 82.8, 77.2])], bw=72)}
</div>
<div class="col grow" style="gap:22px; align-self:stretch; justify-content:center">
<div class="card t-wrong">{icon("Warning", "wrong")}<div><p class="ct">What happened</p><p class="cx">Reference solutions: lower on every test set, 75.3 → 72.1</p></div></div>
<div class="card t-warn">{icon("Lightbulb", "warn")}<div><p class="ct">Why</p><p class="cx">It had memorised 89.0% of the training questions (test: 0.0%). It learned the format, not new math.</p></div></div>
<div class="card t-sft">{icon("CheckCircle", "sft")}<div><p class="ct">What we changed</p><p class="cx">It answered each question 8 times. SFT on its 25,924 right answers: 77.2</p></div></div>
</div>
</div>
<aside>SAI, 60 seconds. The grey bars are the base model. The light blue bars are SFT on the reference solutions: lower on every test set, from seventy-five point three to seventy-two point one over all questions. That was our surprise, so we tested why. We gave the base model the first half of each training question. For eighty-nine percent of them it wrote the second half word for word. For test questions: zero. So the model had already memorised the training data in pretraining. Copying it again taught the answer format, not new math. So we changed the data. We let the model answer each training question eight times and kept its twenty-six thousand right answers. SFT on those is the dark blue bar: seventy-seven point two, above the base model on every test set. So the data was the problem, not SFT. (If asked: on GSM8K test the gain is significant for all three runs, exact McNemar test. The method is rejection-sampling fine-tuning, Yuan et al. 2023.) Ashrith continues with DPO.</aside>
</section>"""

chips8 = [("63", 1), ("84", 0), ("63", 1), ("42", 0), ("63", 1), ("52", 0), ("63", 1), ("63", 1)]
chips_rw = "".join(f'<p class="chip {"ch-r" if ok else "ch-w"}">{a}</p>' for a, ok in chips8)
S["dpo-how"] = f"""<section id="dpo-how" data-transition="fade">
{head("Method 2 · DPO (direct preference optimization)", "DPO: prefer the right answer over the wrong one", "e-dpo")}
<div class="how" style="grid-template-columns:1fr 1fr 1fr">
{how(1, "dpo", "Book", "Answer each question 8 times", "Before training, once")}
{how(2, "dpo", "Search", "Pair one right with one wrong", "A rule checks the final number")}
{how(3, "dpo", "ThumbsUp", "Train on the pairs", "Right more likely, wrong less likely")}
</div>
<p class="exhead">Example</p>
<div class="exrow" style="grid-template-columns:1fr 1fr 1fr">
{ex("8 answers of the base model", "dpo", f'<p class="cx" style="color:{C["mute"]}">Zoo question, final numbers:</p><div class="chips">{chips_rw}</div>')}
{ex("One pair", "dpo", '<p class="pill t-right c-right">✓ 21 × 2 = 42<br>21 + 42 = 63</p><p class="pill t-wrong c-wrong">✗ 21 + 42 = 63<br>21 + 63 = 84</p>')}
{ex("Training on the pair", "dpo", '<p class="bx"><b class="c-right">▲ right answer:</b> more likely</p><p class="bx"><b class="c-wrong">▼ wrong answer:</b> less likely</p><p class="cx" style="color:#566078">…and stay close to the starting model</p>')}
</div>
<aside>ASHRITH, 50 seconds. Three clicks. The second method is DPO, direct preference optimization. It does not need a reference solution. It has three steps. First, before training, the model answers each training question eight times. Second, a rule checks the final number, and we pair one right answer with one wrong answer. Third, we train on the pairs: the right answer becomes more likely, the wrong one less likely, and the model must stay close to where it started. Now the zoo question. CLICK. The base model's eight real answers: five say sixty-three, which is right, three are wrong. CLICK. We pair one right and one wrong answer. Over all questions we made ten thousand pairs. CLICK. Training makes the right answer more likely and the wrong one less likely. Note that the pairs are made once, before training, and never renewed. That becomes important.</aside>
</section>"""

S["dpo-res"] = f"""<section id="dpo-res" data-transition="fade">
{head("DPO results", "DPO gained on GSM8K but lost ground on SVAMP", "e-dpo")}
<div class="row" style="gap:56px; align-items:flex-end">
<div class="col" style="gap:14px">
{gchart(["GSM8K test", "SVAMP", "ASDiv", "All 3,793"], [("Base model", C['base'], [64.8, 76.3, 81.5, 75.3]), ("DPO", C['dpo'], [70.2, 72.1, 81.2, 76.7])], bw=86)}
</div>
<div class="col grow" style="gap:16px; align-self:stretch; justify-content:center">
<p class="sl" style="font-size:34px">What else we tried (all 3,793 questions)</p>
{hbars([("Base model", "", 75.3, C['base'], ""), ("DPO", "3 runs", 76.7, C['dpo'], ""), ("3× more pairs + extra term", "3 runs", 77.4, C['dpo'], ""), ("Fresh pairs, 2nd round", "1 run", 75.7, C['dpo2'], ""), ("Start from SFT + extra term", "1 run", 78.4, C['dpo2'], ""), ("GRPO, for reference", "3 runs", 84.0, C['grpo'], "")], lw=400, k=4.6)}
</div>
</div>
<aside>ASHRITH, 50 seconds. On the left, the base model in grey and DPO in orange. DPO gains about five points on GSM8K test, the source of its training questions. But on SVAMP it loses four points, and on ASDiv it does not move. Over all questions: seventy-six point seven against seventy-five point three, a small gain. On the right is what else we tried. Three times more pairs with an extra term from the literature: seventy-seven point four. Fresh pairs from the trained model: seventy-five point seven, one run. Starting DPO from our better SFT model, with the extra term: seventy-eight point four, one run, our best DPO. GRPO is shown for reference: eighty-four. No DPO version came close. (If asked: DPO varies most between runs, 75.0, 78.4, 76.6. The best version was chosen on the validation questions.)</aside>
</section>"""

S["dpo-cost"] = f"""<section id="dpo-cost" data-transition="fade">
{head("DPO cost and lessons", "Most of DPO's time goes into making its pairs", "e-dpo")}
<div class="col" style="gap:10px">
<div class="row" style="gap:6px; align-items:center"><div style="width:{round(5.1 * 280)}px; height:120px; border-radius:12px 0 0 12px; background:{C['dpo']}; display:flex; align-items:center; justify-content:center"><p class="lead b" style="color:#FFFFFF">Sample 53,800 answers, once: 5.1 h</p></div>
<div style="width:{round(0.6 * 280)}px; height:120px; border-radius:0 12px 12px 0; background:{C['dpo2']}; display:flex; align-items:center; justify-content:center"><p class="txt b">35 min</p></div></div>
<p class="txt b" style="margin-left:{round(5.1 * 280) - 120}px">↑ train one run: 35 min</p>
<p class="small">Lab GPU (RTX PRO 6000, 96 GB), standard Hugging Face generation. Bar lengths to scale.</p>
</div>
<div class="row" style="align-items:stretch; flex:1">
<div class="card grow" style="flex-direction:column; align-items:flex-start">{icon("Lightbulb", "navy")}<p class="ct">Why it falls short</p><p class="cx">Our explanation: the pairs come from the starting model and never change, so it keeps learning from old mistakes.</p></div>
<div class="card grow t-dpo" style="flex-direction:column; align-items:flex-start">{icon("Search", "dpo")}<p class="ct">What we tested</p><p class="cx">Fresh pairs: 75.7. Start from SFT + extra term: 78.4, the best DPO. Both 1 run.</p></div>
<div class="card grow t-right" style="flex-direction:column; align-items:flex-start">{icon("Lightning", "right")}<p class="ct">How to improve</p><p class="cx">A fast sampler (vLLM on an H100) made the same 53,800 answers in 10 min. New pairs every round become cheap.</p></div>
</div>
<aside>ASHRITH, 40 seconds. Where does DPO's time go? Before any training, the model must answer every training question eight times: fifty-three thousand eight hundred answers. On our lab GPU, with standard generation, that took five point one hours. One training run then takes only thirty-five minutes. Why does DPO fall short? Our explanation is that its pairs come from the starting model and never change, so it keeps learning from old mistakes. We tested two fixes, one run each: fresh pairs, and a start from SFT. The second was our best DPO, seventy-eight point four. To improve further: with a fast sampler the same answers took ten minutes, so new pairs every round become cheap. Chandra continues with GRPO.</aside>
</section>"""

chips_n = "".join(f'<p class="chip">{a}</p>' for a, ok in chips8)
chips_s = "".join(f'<p class="chip {"ch-r" if ok else "ch-w"}">{1 if ok else 0}</p>' for a, ok in chips8)
S["grpo-how"] = f"""<section id="grpo-how" data-transition="fade">
{head("Method 3 · GRPO (group relative policy optimization)", "GRPO: try 8 times, score each try, learn from the best", "e-grpo")}
<div class="how" style="grid-template-columns:1fr 1fr 1fr 1fr; gap:18px">
{how(1, "grpo", "Play", "Try 8 times", "The student tries a problem 8 times")}
{how(2, "grpo", "CheckCircle", "Score each try", "The teacher only ticks ✓ or crosses ✗")}
{how(3, "grpo", "Chart", "Compare with the average", "Do more of what beat your average")}
{how(4, "grpo", "Clock", "Repeat with new tries", "Fresh tries, every round")}
</div>
<p class="exhead">Example</p>
<div class="exrow" style="grid-template-columns:1fr 1fr 1fr 1fr; gap:18px">
{ex("Try: current model", "grpo", f'<p class="cx" style="color:{C["mute"]}">8 answers, final numbers:</p><div class="chips">{chips_n}</div>')}
{ex("Score", "grpo", f'<p class="cx" style="color:{C["mute"]}">Right = 1, wrong = 0</p><div class="chips">{chips_s}</div><p class="cx b">Average = 5 ÷ 8 = 0.63</p>')}
{ex("Compare", "grpo", '<p class="pill t-right c-right">✓ 1 − 0.63 = +0.37<br>▲ more likely</p><p class="pill t-wrong c-wrong">✗ 0 − 0.63 = −0.63<br>▼ less likely</p>')}
{ex("Repeat", "grpo", '<p class="bx"><b>The updated model makes new answers</b></p><p class="cx">210 rounds × 32 questions × 8 answers</p>')}
</div>
<aside>CHANDRA, 60 seconds. Four clicks. Why did we move on from DPO? DPO learns from answers that were made once, before training. GRPO makes fresh answers at every step. It has four steps. The model tries a problem eight times. A rule scores each try: right or wrong, like a teacher who only ticks or crosses. Each score is compared with the group average. And then it repeats with new tries. Now the zoo question. CLICK. The current model writes eight answers. CLICK. A right final number scores one, a wrong one zero. Five of eight are right, so the average is zero point six three. CLICK. Each score minus the average: a right answer is above the average, so it becomes more likely; a wrong answer becomes less likely. CLICK. The updated model makes new answers: two hundred ten rounds of thirty-two questions. (If asked: the eight answers are real samples of our base model, where GRPO starts. The real update also divides by the spread of the scores. No reference solution and no trained reward model are used.)</aside>
</section>"""

S["compare"] = f"""<section id="compare" data-transition="fade">
{head("Main result", "GRPO solves the most questions on every test set", "e-grpo")}
<div class="row" style="gap:44px; align-items:flex-end">
<div class="col" style="gap:14px">
{gchart(["GSM8K test", "SVAMP", "ASDiv", "All 3,793"], [("Base model", C['base'], [64.8, 76.3, 81.5, 75.3]), ("SFT", C['sft'], [61.0, 66.0, 79.6, 72.1]), ("DPO", C['dpo'], [70.2, 72.1, 81.2, 76.7]), ("GRPO", C['grpo'], [77.8, 81.3, 88.2, 84.0])], bw=56)}
</div>
<div class="col grow" style="gap:22px; align-self:stretch; justify-content:center">
<div class="card t-grpo" style="flex-direction:column; align-items:flex-start; gap:6px"><p class="c-grpo b" style="font-family:'Space Grotesk',Arial,sans-serif; font-size:64px">75.3% → 84.0%</p><p class="cx">all 3,793 questions, base model → GRPO</p></div>
<div class="card" style="flex-direction:column; align-items:flex-start; gap:6px"><p class="ct">3 runs agree</p><p class="cx">84.4 · 83.8 · 83.9</p></div>
<div class="card" style="flex-direction:column; align-items:flex-start; gap:6px"><p class="ct">Better than base in every run</p><p class="cx">on GSM8K and ASDiv (McNemar p &lt; 0.001); on SVAMP in 1 of 3 runs</p></div>
</div>
</div>
<aside>CHANDRA, 40 seconds. All three methods in one chart, with the base model in grey. GRPO, in purple, is the highest on every test set, also on SVAMP and ASDiv, which it never trained on. Over all three thousand seven hundred ninety-three questions it goes from seventy-five point three to eighty-four. Its three runs agree within one point. And with an exact McNemar test it is better than the base model in every run on GSM8K and ASDiv. SVAMP has only three hundred questions, so there it is significant in one run of three.</aside>
</section>"""

S["proof"] = f"""<section id="proof" data-transition="fade">
{head("Proof", "Does GRPO gain because it checks the answer?", "e-grpo")}
<div class="row" style="gap:44px; align-items:flex-end">
<div class="col" style="gap:14px">
{gchart(["GSM8K test", "SVAMP", "ASDiv", "All 3,793"], [("Base model", C['base'], [64.8, 76.3, 81.5, 75.3]), ("GRPO, random score (1 run)", C['grpo2'], [67.8, 73.0, 82.9, 76.9]), ("GRPO, real score", C['grpo'], [77.8, 81.3, 88.2, 84.0])], bw=72)}
</div>
<div class="col grow" style="gap:22px; align-self:stretch; justify-content:center">
<div class="card t-grpo">{icon("CheckCircle", "grpo")}<div><p class="ct">Real score</p><p class="cx">1 if the final number is right, 0 if it is wrong</p></div></div>
<div class="card">{icon("Settings", "base")}<div><p class="ct">Random score (control)</p><p class="cx">1 or 0 by coin flip: the answer is not checked. All else the same.</p></div></div>
<div class="card t-right">{icon("Lightbulb", "right")}<div><p class="ct">Result</p><p class="cx">Random score: 76.9, near the base model. Real score: 84.0. The gain comes from checking the answer.</p></div></div>
</div>
</div>
<aside>CHANDRA, 40 seconds. A fair question: is GRPO better only because it trains more on its own answers, and not because of the score? We tested that with a control run. In real GRPO, each answer gets one if the final number is right and zero if it is wrong. In the control, each answer gets one or zero by a coin flip: the answer is never checked. Everything else is the same: data, steps, time. The control, light purple, stays near the base model: seventy-six point nine. With the real score: eighty-four. So the gain comes from checking whether the answer is right. (If asked: step size mattered, our first run with a ten times smaller learning rate gained nothing. And in 54% of the groups all eight answers were already right, and such a group teaches nothing.)</aside>
</section>"""

S["patterns"] = f"""<section id="patterns" data-transition="fade">
{head("Patterns", "Each method learned its own way of writing")}
<div class="q">{icon("Chat", "navy")}<p>The marbles question from the start: Mazie gives 52 marbles to twins Dallas and Darla. Dallas has 21 left after he dropped 4. How many did Darla get?</p></div>
<div class="row" style="gap:26px; align-items:stretch; flex:1">
<div class="ans fragment" style="border-color:{C['sft']}; padding:0; gap:0"><p class="ct" style="background:{C['sft']}; color:#FFFFFF; padding:16px 26px; border-radius:16px 16px 0 0">After SFT &nbsp;✓ 27</p><p class="bx" style="padding:20px 26px">Dallas had 21+4 = 25 marbles.<br>Mazie gave 52-25 = 27 marbles to Darla.<br>#### 27</p><div class="grow"></div><div class="t-sft" style="margin:0 18px 18px; padding:16px 20px; border-radius:14px"><p class="ct" style="font-size:28px">Short, copies the dataset's format</p><p class="small">≈100 tokens · ends with #### in 99%</p></div></div>
<div class="ans fragment" style="border-color:{C['dpo']}; padding:0; gap:0"><p class="ct" style="background:{C['dpo']}; color:#FFFFFF; padding:16px 26px; border-radius:16px 16px 0 0">After DPO &nbsp;✓ 27</p><p class="bx" style="padding:20px 26px">Dallas has 21 marbles after dropping 4, so he had 21 + 4 = 25 marbles. Mazie gave 52 - 25 = 27 marbles to Darla. Mazie gave Darla 27 marbles. The final numeric answer is: 27</p><div class="grow"></div><div class="t-dpo" style="margin:0 18px 18px; padding:16px 20px; border-radius:14px"><p class="ct" style="font-size:28px">Long, repeats itself</p><p class="small">≈230 tokens · the longest answers</p></div></div>
<div class="ans fragment" style="border-color:{C['grpo']}; padding:0; gap:0"><p class="ct" style="background:{C['grpo']}; color:#FFFFFF; padding:16px 26px; border-radius:16px 16px 0 0">After GRPO &nbsp;✓ 27</p><p class="bx" style="padding:20px 26px">1. Mazie starts with 52 marbles.<br>2. Dallas received 21 + 4 = 25.<br>3. Mazie gave Darla 52 - 25 = 27.</p><div class="grow"></div><div class="t-grpo" style="margin:0 18px 18px; padding:16px 20px; border-radius:14px"><p class="ct" style="font-size:28px">Numbered steps from what is given</p><p class="small">≈180 tokens · nobody asked for numbers</p></div></div>
</div>
<aside>CHANDRA, 35 seconds. Three clicks. Back to the marbles question from the start, where the base model answered four. Now the answer after each method. CLICK. SFT is short and copies the dataset's format, with the four hash marks at the end. CLICK. DPO writes long free text and repeats itself: it says the result three times. CLICK. GRPO writes numbered steps that start from what is given. Nobody asked it to number its steps; it found that this gets more answers right.</aside>
</section>"""

PH = [("Making data", "#C97F2E"), ("Choosing settings", "#8090B8"), ("3 final runs", C['navy']), ("Testing", "#C5CCDA")]
PH = [("Making data", "#5D6B8E"), ("Choosing settings", "#9AA6C4"), ("3 final runs", C['navy']), ("Testing", "#D3D9E5")]


def stack(name, cls, sub, parts, total):
    segs = []
    for (lab, col), h in zip(PH, parts):
        if not h:
            continue
        w = round(h * 118)
        txtc = "#FFFFFF" if col in ("#5D6B8E", C['navy']) else C['navy']
        lab_html = f'<p class="txt b" style="color:{txtc}">{h:.1f}</p>' if w >= 70 else ""
        segs.append(f'<div style="width:{w}px; height:100px; background:{col}; display:flex; align-items:center; justify-content:center">{lab_html}</div>')
    return (f'<div class="hrow"><div class="hl" style="width:230px"><p class="{cls} b" style="font-family:Space Grotesk,Arial,sans-serif; font-size:40px">{name}</p><p class="small">{sub}</p></div>'
            f'<div class="row" style="gap:3px">{"".join(segs)}</div><p class="lead b">{total}</p></div>')


S["cost"] = f"""<section id="cost" data-transition="fade">
{head("Cost and time", "Real total time: SFT 2.0 h, GRPO 6.7 h, DPO 10.7 h")}
{legend(PH)}
<div class="col" style="gap:34px; flex:1; justify-content:center">
{stack("SFT", "c-sft", "lab GPU", [0, 0.8, 0.2, 1.0], "2.0 h")}
{stack("DPO", "c-dpo", "lab GPU", [5.1, 2.9, 1.2, 1.5], "10.7 h")}
{stack("GRPO", "c-grpo", "rented H100", [0, 3.4, 1.8, 1.5], "6.7 h")}
</div>
<div class="row" style="align-items:stretch">
<div class="card grow">{icon("Clock", "navy")}<div><p class="ct">One training run</p><p class="cx">SFT 5.5 min · DPO 35 min (after 5.1 h of sampling) · GRPO 55 min</p></div></div>
<div class="card grow">{icon("Database", "navy")}<div><p class="ct">Hardware and money</p><p class="cx">Lab RTX PRO 6000 (96 GB). GRPO on a rented H100: about $4 per run</p></div></div>
<div class="card grow">{icon("Lightning", "navy")}<div><p class="ct">Answering at scale</p><p class="cx">0.2–0.4 s per question: about 3–5 GPU-days per million questions</p></div></div>
</div>
<aside>CHANDRA, 45 seconds. What it cost in real time, for each method, from making the data to testing. SFT: two hours in total. DPO: almost eleven hours, and almost half of that is making its pairs. GRPO: about seven hours, most of it choosing settings, because one GRPO run takes about an hour on a rented H100, about four dollars. One single training run takes five and a half minutes for SFT, thirty-five minutes for DPO, and fifty-five minutes for GRPO. To answer, all models cost the same, because they have the same size: a full test run of three thousand seven hundred ninety-three questions takes fifteen to twenty-six minutes, which is about zero point two to zero point four seconds per question. That is three to five GPU-days per million questions. Sai shows the first check.</aside>
</section>"""

S["arith"] = f"""<section id="arith" data-transition="fade">
{head("Check 1 · arithmetic script", "A script recomputes every calculation the models write")}
<div class="row" style="gap:22px; align-items:center">
<div class="box" style="flex:none; width:560px"><p class="small b">Model answer (illustration)</p><p class="bx">Dallas got 21 + 4 = 25.<br>Darla got 52 − 25 = 28.</p></div>
<p class="lead" style="color:{C['mute']}">→</p>
<div class="col" style="align-items:center; gap:6px">{icon("Search", "navy")}<p class="small">finds each step</p></div>
<p class="lead" style="color:{C['mute']}">→</p>
<div class="col" style="align-items:center; gap:6px">{icon("Code", "navy")}<p class="small">recomputes</p></div>
<p class="lead" style="color:{C['mute']}">→</p>
<div class="col grow" style="gap:10px"><p class="pill t-right c-right" style="text-align:center">21 + 4 = 25 ✓</p><p class="pill t-wrong c-wrong" style="text-align:center">52 − 25 = 28 ✗ (should be 27)</p></div>
</div>
<div class="row" style="gap:50px; align-items:center; flex:1">
<div class="col grow" style="gap:20px">
<p class="sl" style="font-size:36px">Answers with a wrong calculation (%)</p>
{hbars([("Base model", "", 1.8, C['base'], ""), ("SFT", "", 4.0, C['sft'], ""), ("DPO", "", 2.2, C['dpo'], ""), ("GRPO", "", 1.4, C['grpo'], "")], lw=230, k=140, track=700)}
</div>
<div class="col" style="width:720px; gap:18px">
<div class="card t-warn"><div><p class="ct">97.5–98.7% of all steps are right</p><p class="cx">for every model: the mistakes are in the plan, not the arithmetic</p></div></div>
<div class="card"><div><p class="ct">Tested first on reference solutions</p><p class="cx">finds 80.3% of the steps, false alarm on 0.1%, catches 86.0% of planted errors</p></div></div>
</div>
</div>
<aside>SAI, 45 seconds. Now the checks our proposal promised, beyond the final number. Check one is the arithmetic script. It reads an answer, finds every calculation step, like fifty-two minus twenty-five equals twenty-eight, recomputes it, and marks it right or wrong. We first tested the script on the reference solutions: it finds eighty percent of the steps, almost never gives a false alarm, and catches eighty-six percent of errors we planted. The result: every model calculates well. Ninety-eight percent of all steps are right. SFT has the most answers with a wrong calculation, four percent, and GRPO the fewest. So the errors of these models are mostly in the plan, like the unused fifty-two, not in the arithmetic.</aside>
</section>"""

S["judge"] = f"""<section id="judge" data-transition="fade">
{head("Check 2 · LLM as judge", "An LLM judge grades every step of the reasoning")}
<div class="row" style="gap:22px; align-items:center">
<div class="box" style="flex:none; width:380px; align-items:center"><p class="ct">Any test answer</p><p class="small">any model, any run</p></div>
<p class="lead" style="color:{C['mute']}">→</p>
<div class="card" style="flex:none; width:600px">{icon("Chat", "navy")}<div><p class="ct">Claude Haiku 5.5</p><p class="cx">fixed rubric, step by step, blind to the model</p></div></div>
<p class="lead" style="color:{C['mute']}">→</p>
<div class="col grow" style="gap:8px"><p class="pill t-right c-right" style="text-align:center">2 · fully valid</p><p class="pill t-warn" style="text-align:center; color:#8A6508">1 · partly correct</p><p class="pill t-wrong c-wrong" style="text-align:center">0 · invalid</p></div>
</div>
<div class="row" style="gap:44px; align-items:flex-end">
<div class="col" style="gap:12px">
{gchart(["GSM8K test", "SVAMP", "ASDiv", "All 3,793"], [("Base model", C['base'], [64.5, 72.0, 81.6, 74.9]), ("SFT", C['sft'], [57.1, 61.1, 77.0, 68.8]), ("DPO", C['dpo'], [66.9, 66.2, 79.4, 74.0]), ("GRPO", C['grpo'], [75.2, 75.3, 86.5, 81.7])], k=4.4, bw=58, unit="Answers graded 2, fully valid reasoning (%)")}
</div>
<div class="card t-grpo grow" style="flex-direction:column; align-items:flex-start; gap:8px"><p class="c-grpo b" style="font-family:'Space Grotesk',Arial,sans-serif; font-size:64px">81.7%</p><p class="cx">of GRPO answers have fully valid reasoning (base: 74.9%)</p><p class="cx b">The reward checked only the final number, yet the reasoning improved too.</p></div>
</div>
<aside>CHANDRA, 40 seconds. Check two. Our reward checks only the final number, so a model could learn to reach it with bad reasoning. An LLM judge, Claude Haiku five point five, read every test answer of every run, almost thirty-eight thousand, and graded the reasoning step by step: two for fully valid, one for partly correct, zero for invalid. The chart shows the share graded two. GRPO is highest on every test set: eighty-one point seven percent over all questions, against seventy-four point nine for the base model. So the extra right answers of GRPO come with valid reasoning, not with a shortcut. Ashrith shows how we checked the judge.</aside>
</section>"""

cm = [("Invalid (57)", [96.5, 0.0, 3.5], [0]), ("Partly (40)", [70.0, 25.0, 5.0], [0, 1]), ("Valid (203)", [1.0, 4.9, 94.1], [2])]
cm_html = ""
for lab, vals, hi in cm:
    cm_html += f'<p class="cell" style="background:none; font-weight:700">{lab}</p>'
    for j, v in enumerate(vals):
        cls = "hi" if (j in hi and not (lab.startswith("Partly") and j == 0)) else ("hi2" if (lab.startswith("Partly") and j == 0) else "")
        cm_html += f'<p class="cell ctr {cls}">{v:.1f}</p>'
prf = [("Fully valid", 97.9, 94.1, 96.0, "t-right"), ("Partly correct", 50.0, 25.0, 33.3, "t-warn"), ("Invalid", 64.7, 96.5, 77.5, ""), ("Macro average", 70.9, 71.9, 68.9, "")]
prf_html = "".join(f'<p class="cell b {t}">{n}</p>' + "".join(f'<p class="cell ctr {t}">{v:.1f}</p>' for v in vs) for n, *vs, t in prf)
S["humans"] = f"""<section id="humans" data-transition="fade">
{head("Check 3 · hand grading", "We graded 300 answers by hand, blind")}
<div class="row" style="gap:50px; align-items:center; flex:1">
<div class="col" style="width:640px; gap:24px">
<div class="card" style="background:none; padding:0">{icon("Users", "navy")}<div><p class="ct">Two of us grade each answer, blind</p><p class="cx">the third settles the 36 disagreements</p></div></div>
<div class="card"><p class="num-big" style="font-family:'Space Grotesk',Arial,sans-serif; font-size:64px; font-weight:700; width:250px">88.0%</p><div><p class="ct">two people agree</p><p class="cx">κ = 0.77</p></div></div>
<div class="card"><p style="font-family:'Space Grotesk',Arial,sans-serif; font-size:64px; font-weight:700; width:250px">85.3%</p><div><p class="ct">judge agrees with us</p><p class="cx">κ = 0.71</p></div></div>
<p class="txt c-right b">All 50 right answers of GRPO that we graded had valid reasoning.</p>
</div>
<div class="col grow" style="gap:16px">
<p class="ct" style="text-align:center">Judge's grade, % of each human grade</p>
<div class="grid" style="grid-template-columns:260px 1fr 1fr 1fr">
<p class="cell-h">Our grade</p><p class="cell-h ctr">Invalid</p><p class="cell-h ctr">Partly</p><p class="cell-h ctr">Valid</p>
{cm_html}
</div>
<div class="grid" style="grid-template-columns:260px 1fr 1fr 1fr">
<p class="cell-h">Judge vs us</p><p class="cell-h ctr">Precision</p><p class="cell-h ctr">Recall</p><p class="cell-h ctr">F1</p>
{prf_html}
</div>
</div>
</div>
<aside>ASHRITH, 45 seconds. A judge is only useful if people agree with it. We graded three hundred answers by hand, blind: we did not know which model wrote them. Two of us graded each answer, and the third settled the thirty-six disagreements. Two people agree on eighty-eight percent. The judge agrees with our final grade on eighty-five percent. Look at the table. For fully valid answers, the class we report, the judge is reliable: precision ninety-eight, recall ninety-four. Its weak class is partly correct: in seventy percent of those, the judge says invalid. It is stricter than we are. That is why we report only the fully valid share. And all fifty right answers of GRPO that we graded had valid reasoning.</aside>
</section>"""

S["bonus"] = f"""<section id="bonus" data-transition="fade">
{head("Bonus", "We also combined the methods")}
<div class="col" style="gap:22px; flex:1; justify-content:center">
{hbars([("Base model", "", 75.3, C['base'], "Starting point"),
        ("GRPO", "3 runs", 84.0, C['grpo'], "Our best method"),
        ("GRPO after SFT", "1 run", 82.4, C['grpo2'], "Keeps SFT's format, but stopped ending its answers"),
        ("SFT on its own right answers", "3 runs", 77.2, C['sft'], "The SFT version that beats the base model"),
        ("DPO, 3× pairs + extra term", "3 runs", 77.4, C['dpo'], "Small gain over plain DPO (76.7)"),
        ("DPO with fresh pairs", "1 run", 75.7, C['dpo2'], "Better on SVAMP and ASDiv, worse on GSM8K"),
        ("DPO from SFT + extra term", "1 run", 78.4, C['dpo2'], "Best DPO: better than its SFT start (77.4)")], lw=470, k=5.4, note_w=640)}
</div>
<aside>ASHRITH, 35 seconds. We also combined the methods. GRPO after SFT: eighty-two point four, not better than GRPO alone, and that model stopped ending its answers, so a test run took an hour. SFT on its own right answers is the SFT that beats the base model. For DPO, more pairs gave a small gain, fresh pairs did not help overall, and starting from our better SFT model with the extra term gave the best DPO, seventy-eight point four. Still, nothing beats GRPO from the base model. The one-run results are first signals, not final results.</aside>
</section>"""

def concl(name, cls, ic, version, frm, to, verdict, vcls, why):
    return (f'<div class="card" style="gap:26px; padding:14px 28px">{icon(ic, cls)}'
            f'<div class="col" style="width:300px; gap:2px"><p class="{"c-" + cls} b" style="font-family:Space Grotesk,Arial,sans-serif; font-size:44px">{name}</p><p class="small">{version}</p></div>'
            f'<p class="b" style="font-family:Space Grotesk,Arial,sans-serif; font-size:52px; width:390px">{frm} → {to}</p>'
            f'<p class="pill {vcls}" style="width:260px; text-align:center">{verdict}</p>'
            f'<p class="cx grow">{why}</p></div>')


S["conclusion"] = f"""<section id="conclusion" data-transition="fade">
{head("Conclusion", "Learning from its own scored answers worked best")}
<p class="cunit">Exact-match solve rate (%), all 3,793 test questions: base model → our best version (3 runs)</p>
<div class="col" style="gap:16px">
{concl("SFT", "sft", "Book", "on its own right answers", "75.3", "77.2", "+1.9 small gain", "t-sft c-sft", "Reference solutions lowered it (72.1): the model had memorised them.")}
{concl("DPO", "dpo", "ThumbsUp", "3× pairs + extra term", "75.3", "77.4", "+2.1 small gain", "t-dpo c-dpo", "Pairs are made once and go stale. Most of its time is making pairs.")}
{concl("GRPO", "grpo", "Activity", "right/wrong score", "75.3", "84.0", "+8.7 clear gain", "t-grpo c-grpo", "Best on every test set, with valid reasoning. Checking the answer is the cause.")}
</div>
<p class="sl">How to improve</p>
<div class="row" style="gap:20px">
<div class="card grow t-sft" style="padding:18px 24px">{icon("Book", "sft")}<div><p class="ct">SFT: new questions</p><p class="cx">not seen in pretraining</p></div></div>
<div class="card grow t-dpo" style="padding:18px 24px">{icon("Lightning", "dpo")}<div><p class="ct">DPO: fresh pairs</p><p class="cx">every round (10 min each)</p></div></div>
<div class="card grow t-grpo" style="padding:18px 24px">{icon("Star", "grpo")}<div><p class="ct">GRPO: harder questions</p><p class="cx">54% of groups were all right</p></div></div>
</div>
<aside>SAI, 45 seconds. To conclude, the best version of each method over all three thousand seven hundred ninety-three questions. SFT on its own right answers: from seventy-five point three to seventy-seven point two, a small gain. With the dataset's reference solutions it went down, because the model had memorised them. DPO: seventy-seven point four, also a small gain; its pairs are made once and go stale, and most of its time goes into making them. GRPO: eighty-four, a clear gain, best on every test set, with valid reasoning, and the random-score control shows that checking the answer is the cause. How to improve each one. SFT: train on new questions that the model has not seen. DPO: make new pairs every round; a fast sampler makes them in ten minutes. GRPO: use harder questions, because in more than half of the groups all eight answers were already right, and such groups teach nothing. (Limits, if asked: one model size; about 13 of 100 graded wrong answers had a faulty question or gold answer; one-run results such as DPO after SFT, 78.4, need more runs.) Thank you.</aside>
</section>"""

S["thanks"] = f"""<section id="thanks" data-transition="fade" style="justify-content:center; gap:28px">
<h1>Thank you</h1>
<p class="lead" style="color:{C['mute']}">Questions?</p>
<p class="tnum">Team 11</p>
<p class="txt">Chandra Rup Daka · Ashrith Vadde · Sai Shreya Reddy Pasam</p>
</section>"""

rows = [("Base model", [64.8, 76.3, 81.5, 75.3], ""), ("SFT, reference solutions", [61.0, 66.0, 79.6, 72.1], ""), ("SFT, own right answers", [67.9, 78.3, 82.8, 77.2], ""),
        ("DPO", [70.2, 72.1, 81.2, 76.7], ""), ("GRPO", [77.8, 81.3, 88.2, 84.0], "t-grpo"), ("GRPO, random score (1 run)", [67.8, 73.0, 82.9, 76.9], "")]
tbl = "".join(f'<p class="cell b {t}">{n}</p>' + "".join(f'<p class="cell ctr {t}">{v:.1f}</p>' for v in vs) for n, vs, t in rows)
S["backup-sets"] = f"""<section id="backup-sets" data-transition="fade">
{head("Backup", "Solve rate on each test set")}
<div class="grid" style="grid-template-columns:560px 1fr 1fr 1fr 1fr">
<p class="cell-h">Exact-match solve rate (%)</p><p class="cell-h ctr">GSM8K test (1,319)</p><p class="cell-h ctr">SVAMP (300)</p><p class="cell-h ctr">ASDiv (2,174)</p><p class="cell-h ctr">All (3,793)</p>
{tbl}
</div>
<p class="small">Mean of 3 runs unless marked. Exact McNemar test vs base: GRPO significant on GSM8K and ASDiv in all 3 runs, on SVAMP in 1 of 3.</p>
<aside>Only if asked. The combined number gives ASDiv the most weight, because it has 2,174 of the 3,793 questions. This table shows each test set alone.</aside>
</section>"""

S["backup-instruct"] = f"""<section id="backup-instruct" data-transition="fade" hidden>
{head("Backup", "The proposal's Instruct model had little left to learn")}
<div class="row" style="gap:60px; align-items:flex-end">
<div class="col" style="gap:12px">
{gchart(["Qwen2.5-1.5B-Instruct (proposal)", "Qwen2.5-1.5B base (main study)"], [("Before training", C['base'], [70.1, 64.8]), ("After GRPO", C['grpo'], [72.9, 77.8])], bw=210, k=6.3)}
</div>
<div class="card grow" style="flex-direction:column; align-items:flex-start"><p class="ct">Why we switched</p><p class="cx">Qwen's technical report: the Instruct model was already post-trained with SFT, DPO and GRPO.</p><p class="cx">We ran the full study on it first; almost nothing moved. The order of the methods is the same on both models.</p></div>
</div>
<p class="src">GSM8K test, exact-match solve rate (%), mean of 3 runs. Instruct numbers use the original answer reader.</p>
<aside>CHANDRA, only if asked. Our proposal named the Instruct version. We ran all three methods on it first and almost nothing moved, because, according to Qwen's technical report, the Instruct model was already post-trained with these same methods. So we repeated the whole study on the base model.</aside>
</section>"""

ORDER = ["cover", "problem", "data", "sft-how", "sft-res", "dpo-how", "dpo-res", "dpo-cost", "grpo-how", "compare", "proof",
         "patterns", "cost", "arith", "judge", "humans", "bonus", "conclusion", "thanks", "backup-sets", "backup-instruct"]
DECK = {
    "v": 5, "createdOnFiles": {"v": 1, "at": "2026-12-01T20:00:00Z"}, "lists": "css", "format": {"v": 1, "shared": ["project/deck.css"]},
    "title": "Comparing SFT, DPO, and GRPO for Mathematical Reasoning", "cover": "cover", "order": ORDER,
    "sections": {
        "intro": {"description": "The question before and after training, the data and the metric.", "start": "cover"},
        "sft": {"description": "SFT: how it works and the results of both versions.", "start": "sft-how"},
        "dpo": {"description": "DPO: how it works, results and variants, cost and lessons.", "start": "dpo-how"},
        "grpo": {"description": "GRPO: why and how, the comparison, proof, patterns and real hours.", "start": "grpo-how"},
        "checks": {"description": "The arithmetic script, the LLM judge and the hand grading.", "start": "arith"},
        "close": {"description": "Bonus experiments, conclusion and backup slides.", "start": "bonus"},
    },
    "faces": {
        "space-grotesk": {"family": "Space Grotesk", "href": "https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@300..700&display=swap"},
        "inter": {"family": "Inter", "href": "https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap"},
        "caveat": {"family": "Caveat", "href": "https://fonts.googleapis.com/css2?family=Caveat:wght@700&display=swap"},
    },
    "designSystems": [],
}


def w(path, text):
    io.open(path, "w", encoding="utf-8", newline="\n").write(text)


w(P / "deck.css", CSS.strip() + "\n")
w(P / "deck.json", json.dumps(DECK, indent=1, ensure_ascii=False) + "\n")
for sid in ORDER:
    assert f'id="{sid}"' in S[sid], sid
    w(P / "slides" / f"{sid}.html", S[sid] + "\n")

BASE = """* { margin: 0 } body { font: 32px/1.2 sans-serif; background:#888 }
.pvwrap > section { width: 1920px !important; height: 1080px !important; overflow: hidden !important; box-sizing: border-box !important; position: relative; isolation: isolate }
aside { display: none !important }
h1 { font-size: 96px; font-weight: 600 } h2 { font-size: 64px; font-weight: 600 }
x-shape, x-icon, x-embed { display: block }
x-icon { border-radius: 50%; background: rgba(255,255,255,0.55) }
.pvwrap { display:grid; grid-template-columns:1920px 1920px; gap:20px; zoom:0.5 }
.fragment { opacity:1 !important } .arrive { animation: none !important }"""
fonts = "".join(f'<link rel="stylesheet" href="{f["href"]}">' for f in DECK["faces"].values())
for n in range(0, len(ORDER), 4):
    body = "".join(S[s].replace(" hidden>", ">") for s in ORDER[n:n + 4])
    w(ROOT / f"sheet{n // 4 + 1}.html", f"<!doctype html><meta charset=utf-8>{fonts}<style>{BASE}\n{CSS}</style><div class=pvwrap>{body}</div>")
print("built", len(ORDER), "slides")
