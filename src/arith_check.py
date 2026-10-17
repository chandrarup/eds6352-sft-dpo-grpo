"""Arithmetic step checker: extract explicitly written calculations and recompute them.

Supported forms (after normalisation): chains like `a op b = c`, `a op b = c op d = e`, GSM8K `<<a op b=c>>`
annotations, LaTeX (\\times, \\cdot, \\div, \\frac{a}{b}, \\text{..}), `x`/`×` multiplication, `$`, thousands
commas and `%`. A step is a pair of adjacent `=`-separated sides that both parse as arithmetic, at least one of
which contains an operator. Anything else is not extracted (it is never counted as a pass).

python -m src.arith_check validate               # checks on GSM8K reference solutions
python -m src.arith_check score --systems ...    # per-system metrics on study/eval/<system>/*_predictions.jsonl
"""
import argparse
import ast
import math
import json
import operator
import random
import re
from pathlib import Path

from src.common import ROOT, load_gsm8k

# ----------------------------------------------------------------------------------- normalisation
_LATEX = [
    (r"\\text\{[^{}]*\}", " "), (r"\\mathrm\{[^{}]*\}", " "), (r"\\(?:left|right)", ""),
    (r"\\times|\\cdot|×|·|∗", "*"), (r"\\div|÷", "/"), (r"\\[\(\)\[\]]", " "), (r"\\,|\\;|\\!|\\ ", " "),
    (r"\\\$|\$", ""), (r"\\%", "%"), (r"−|–", "-"), (r"\\approx|≈", "="), (r"\^", "**"),
]
_FRAC = re.compile(r"\\[dt]?frac\{([^{}]+)\}\{([^{}]+)\}")


def normalise(text: str) -> str:
    text = re.sub(r"<<[^>]*>>", " ", text)  # model outputs rarely contain these; references handled separately
    for _ in range(3):
        text = _FRAC.sub(r"((\1)/(\2))", text)
    for pat, rep in _LATEX:
        text = re.sub(pat, rep, text)
    text = re.sub(r"(?<=\d),(?=\d{3}\b)", "", text)                # 1,200 -> 1200
    # unit words between a number and an operator: "12 slices * 1/3" -> "12 * 1/3"
    text = re.sub(r"(?<=\d)\s*[A-Za-z]{2,12}(?:/[A-Za-z]{1,8})?(?:\s+[A-Za-z]{2,12})?\s*(?=(?:[*/+]|[xX×]|-\s)\s*\$?\d)",
                  " ", text)
    text = re.sub(r"(?<=[\d)])\s*[xX]\s*(?=[\d(])", " * ", text)     # 3 x 60 -> 3 * 60
    text = re.sub(r"[{}]", " ", text)
    return text


# ----------------------------------------------------------------------------------- safe evaluation
_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
        ast.Pow: lambda a, b: a ** b if abs(b) <= 12 else float("nan")}


def _eval(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return float(node.value)
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval(node.left), _eval(node.right))
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        v = _eval(node.operand)
        return -v if isinstance(node.op, ast.USub) else v
    raise ValueError("unsupported")


def safe_eval(expr: str):
    expr = re.sub(r"(\d+(?:\.\d+)?)\s*%", r"(\1/100)", expr)
    if len(expr) > 200:
        return None
    try:
        v = _eval(ast.parse(expr, mode="eval").body)
    except (SyntaxError, ValueError, ZeroDivisionError, RecursionError, TypeError, OverflowError):
        return None
    return v if isinstance(v, float) and math.isfinite(v) else None


_ARITH = r"[\d.\s+\-*/()%]"
_TAIL = re.compile(rf"(?:^|(?<=[^\w.]))([-(]*\d{_ARITH}*)$")   # arithmetic suffix of the text before '='
_HEAD = re.compile(rf"^\s*([-(]*\d{_ARITH}*)")                  # arithmetic prefix of the text after '='
_HAS_OP = re.compile(r"\d%?\s*[+\-*/]\s*[\d(]|\)\s*[+\-*/]|[+\-*/]\s*\(")


def _clean(seg: str) -> str:
    seg = re.sub(r"\s+", " ", seg).strip()
    # a fragment left dangling after text was stripped ("3 * <text>") is not a complete expression
    if re.search(r"[+\-*/]$", seg) or re.match(r"^[*/+]", seg):
        return ""
    seg = seg.rstrip("( ").lstrip(") ").strip()
    if re.match(r"^0\d", seg):  # "3:00 - 2.67": a clock time, not a number
        return ""
    while seg.count("(") > seg.count(")") and seg.startswith("("):  # unmatched leading '('
        seg = seg[1:].strip()
    while seg.count(")") > seg.count("(") and seg.endswith(")"):    # unmatched trailing ')'
        seg = seg[:-1].strip()
    return seg


_ALGEBRA = re.compile(r"(?<![A-Za-z])\d*[a-zA-Z](?![A-Za-z])\s*[+\-*/=]|[+\-*/=]\s*\(?\d*[a-zA-Z](?![A-Za-z'])")


def _leading_number(seg: str):
    m = re.match(r"\(*\s*(-?\d+(?:\.\d+)?)", seg)
    return float(m.group(1)) if m else None


def _decimals(s: str) -> int:
    m = re.search(r"\.(\d+)\s*$", s.strip().rstrip("%)"))
    return len(m.group(1)) if m else 0


def step_correct(lhs_val, rhs_val, rhs_text) -> bool:
    if abs(lhs_val - rhs_val) <= 1e-4 * max(1.0, abs(rhs_val)):
        return True
    d = _decimals(rhs_text)  # accept rounding or truncation to the precision written on the right-hand side
    if d > 4:
        return False
    scale = 10 ** d
    candidates = {round(lhs_val, d), math.floor(lhs_val * scale) / scale, math.ceil(lhs_val * scale) / scale}
    return any(abs(c - rhs_val) <= 1e-9 * max(1.0, abs(rhs_val)) for c in candidates)


def extract_steps(text: str) -> list[dict]:
    steps = []
    for line in normalise(text).splitlines():
        if _ALGEBRA.search(line):  # equations with variables are not arithmetic steps
            continue
        parts = line.split("=")
        # each '=' pairs the arithmetic just before it with the arithmetic just after it, so a chain
        # a = b = c yields (a, b) and (b, c) when the middle part is pure arithmetic
        for left, right in zip(parts, parts[1:]):
            ma, mb = _TAIL.search(left.rstrip()), _HEAD.match(right)
            a = _clean(ma.group(1)) if ma else None
            b = _clean(mb.group(1)) if mb else None
            if not a or not b or not (_HAS_OP.search(a) or _HAS_OP.search(b)):
                continue
            va, vb = safe_eval(a), safe_eval(b)
            if va is None or vb is None:
                continue
            # running chain "3 * 60 = 180 * 2 = 360": the right side continues from the left result
            if _HAS_OP.search(a) and _HAS_OP.search(b) and not step_correct(va, vb, b):
                lead = _leading_number(b)
                if lead is not None and step_correct(va, lead, str(lead)):
                    continue
            # a step is "expression = result": "4 dozen = 4 * 12" (operator only on the right) is a definition
            if not _HAS_OP.search(a):
                continue
            ok = step_correct(va, vb, b)
            if not ok and b.endswith("%") and not _HAS_OP.search(b):  # "18 / 450 * 100 = 4%"
                ok = step_correct(va, vb * 100, b.rstrip("%"))
            steps.append({"expr": a, "result": b, "value": va, "stated": vb, "correct": ok})
    return steps


# ----------------------------------------------------------------------------------- validation on references
def annotation_steps(answer: str) -> list[dict]:
    out = []
    for expr, res in re.findall(r"<<([^=<>]+)=([^<>]+)>>", answer):
        va, vb = safe_eval(normalise(expr)), safe_eval(normalise(res))
        if va is not None and vb is not None:
            out.append({"expr": expr, "value": va, "stated": vb})
    return out


def _matches(ann, steps):
    return any(abs(s["stated"] - ann["stated"]) <= 1e-6 * max(1, abs(ann["stated"]))
               and abs(s["value"] - ann["value"]) <= 1e-6 * max(1, abs(ann["value"])) for s in steps)


def validate(out_path: Path, n_perturb: int = 500):
    """Recall of annotated steps from the plain reference text, false alarms on correct references,
    and detection of deliberately wrong results (one annotated result perturbed per solution)."""
    rng = random.Random(0)
    refs = [r["answer"] for r in load_gsm8k("test")]
    n_ann = n_found = n_steps = n_flagged = 0
    for ans in refs:
        anns = annotation_steps(ans)
        plain = re.sub(r"<<[^>]*>>", "", ans)
        steps = extract_steps(plain)
        n_ann += len(anns)
        n_found += sum(_matches(a, steps) for a in anns)
        n_steps += len(steps)
        n_flagged += sum(not s["correct"] for s in steps)
    # perturbation: change the written result of one extracted step and check it is flagged
    detected = tried = 0
    for ans in rng.sample(refs, len(refs)):
        if tried >= n_perturb:
            break
        plain = re.sub(r"<<[^>]*>>", "", ans)
        m = [m for m in re.finditer(r"=\s*\$?(\d+(?:\.\d+)?)", plain)]
        steps = extract_steps(plain)
        if not m or not steps:
            continue
        hit = rng.choice(m)
        old = hit.group(1)
        new = str(int(float(old)) + rng.choice([1, 2, 10])) if "." not in old else str(float(old) + 1.5)
        wrong = plain[: hit.start(1)] + new + plain[hit.end(1):]
        before = sum(not s["correct"] for s in steps)
        after = sum(not s["correct"] for s in extract_steps(wrong))
        tried += 1
        detected += after > before
    res = {
        "reference_solutions": len(refs),
        "annotated_steps": n_ann,
        "annotated_steps_recovered_from_plain_text": n_found,
        "recall_vs_annotations": n_found / n_ann,
        "extracted_steps": n_steps,
        "false_error_flags_on_correct_references": n_flagged,
        "false_flag_rate": n_flagged / max(1, n_steps),
        "perturbed_solutions": tried,
        "perturbations_detected": detected,
        "detection_rate": detected / max(1, tried),
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(res, indent=2))
    print(json.dumps(res, indent=2))


# ----------------------------------------------------------------------------------- scoring model outputs
def score(systems: list[str], eval_root: Path, out_root: Path, datasets=("gsm8k", "svamp", "asdiv")):
    out_root.mkdir(parents=True, exist_ok=True)
    table = {}
    for sysname in systems:
        table[sysname] = {}
        for ds in datasets:
            f = eval_root / sysname / f"{ds}_predictions.jsonl"
            if not f.exists():
                continue
            rows = [json.loads(l) for l in open(f, encoding="utf-8")]
            n_steps = n_ok = with_steps = with_err = corr = corr_err = 0
            per_item = []
            for r in rows:
                steps = extract_steps(r["completion"])
                bad = sum(not s["correct"] for s in steps)
                n_steps += len(steps)
                n_ok += len(steps) - bad
                with_steps += bool(steps)
                with_err += bad > 0
                if r["correct"]:
                    corr += 1
                    corr_err += bad > 0
                per_item.append({"id": r["id"], "n_steps": len(steps), "n_wrong": bad,
                                 "wrong_steps": [s for s in steps if not s["correct"]]})
            table[sysname][ds] = {
                "responses": len(rows), "steps": n_steps, "step_accuracy": n_ok / max(1, n_steps),
                "steps_per_response": n_steps / len(rows), "responses_with_steps": with_steps / len(rows),
                "responses_with_arith_error": with_err / len(rows),
                "correct_answer_responses": corr,
                "correct_answer_with_arith_error": corr_err / max(1, corr),
            }
            (out_root / sysname.replace("/", "_")).mkdir(exist_ok=True)
            with open(out_root / sysname.replace("/", "_") / f"{ds}_steps.jsonl", "w", encoding="utf-8") as fo:
                for it in per_item:
                    fo.write(json.dumps(it) + "\n")
    (out_root / "summary.json").write_text(json.dumps(table, indent=2))
    return table


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=["validate", "score"])
    p.add_argument("--systems", nargs="*", default=[])
    args = p.parse_args()
    if args.mode == "validate":
        validate(ROOT / "study" / "arith" / "validation.json")
    else:
        print(json.dumps(score(args.systems, ROOT / "study" / "eval", ROOT / "study" / "arith"), indent=2))
