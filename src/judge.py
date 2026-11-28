"""LLM-as-judge for reasoning quality (Anthropic API, Message Batches, structured output).

Commands
  python -m src.judge pilot   --model claude-haiku-5-5 --n 20               # live calls, prints cost per item
  python -m src.judge submit  --model claude-haiku-5-5 --set calib|audit|full [--systems ...]
  python -m src.judge collect --model claude-haiku-5-5 --set ...            # waits for the batch, writes results

Items: calib/audit come from study/audit (page items + key); full = every test solution of the given systems.
Results: study/judge/<model>/<set>/results.jsonl, one line per item with the parsed verdict and token usage.
Credentials: the SDK reads ANTHROPIC_API_KEY (or an `ant auth login` profile).
"""
import argparse
import json
import os
import re
import time
from pathlib import Path

import anthropic
from anthropic.types.message_create_params import MessageCreateParamsNonStreaming
from anthropic.types.messages.batch_create_params import Request

from src.common import ROOT, load_eval_set
from src.steps import split_steps

PROMPT_FILE = ROOT / "src" / "judge_prompt.md"
OUT = ROOT / "study" / "judge"
PRICES = {  # USD per million tokens (input, output), standard rate; batches are half price
    "claude-haiku-5-5": (0.10, 0.50), "claude-sonnet-5-5": (2.00, 10.00), "claude-opus-5-5": (4.00, 20.00)}
ERROR_TYPES = ["arithmetic error", "wrong operation or setup", "misread question", "skipped or unjustified step",
               "invented fact", "answer not supported by the work", "other", "none"]
SCHEMA = {
    "type": "object",
    "properties": {
        "steps": {"type": "array", "items": {
            "type": "object",
            "properties": {"step": {"type": "integer"},
                           "verdict": {"type": "string", "enum": ["correct", "incorrect", "unsupported"]},
                           "reason": {"type": "string"}},
            "required": ["step", "verdict", "reason"], "additionalProperties": False}},
        "first_error_step": {"type": "integer"},
        "error_type": {"type": "string", "enum": ERROR_TYPES},
        "score": {"type": "integer", "enum": [0, 1, 2]},
    },
    "required": ["steps", "first_error_step", "error_type", "score"],
    "additionalProperties": False,
}


def user_message(q, ref, gold, steps):
    body = "\n".join(f"[{i}] {s}" for i, s in enumerate(steps, 1))
    return (f"<question>\n{q}\n</question>\n<reference>\n{ref}\n</reference>\n<gold_answer>{gold}</gold_answer>\n"
            f"<model_solution>\n{body}\n</model_solution>")


def params(model, item, effort):
    return MessageCreateParamsNonStreaming(
        model=model, max_tokens=8000,
        system=PROMPT_FILE.read_text(encoding="utf-8"),
        output_config={"effort": effort, "format": {"type": "json_schema", "schema": SCHEMA}},
        messages=[{"role": "user", "content": user_message(item["q"], item["ref"], item["gold"], item["steps"])}],
    )


# ----------------------------------------------------------------------------------- item sets
def audit_items(kind, audit_dir="audit"):
    page = json.loads(re.search(r'<script type="application/json" id="data">(.*?)</script>',
                                (ROOT / "study" / audit_dir / "audit_page.html").read_text(encoding="utf-8"),
                                re.S).group(1).replace("<\\/", "</"))
    return [{"id": it["id"], "q": it["q"], "ref": it["ref"], "gold": it["gold"], "steps": it["steps"]}
            for it in page["items"] if it["kind"] == kind]


def full_items(systems, datasets=("gsm8k", "svamp", "asdiv")):
    items = []
    for system in systems:
        for ds in datasets:
            refs = {r["id"]: r for r in load_eval_set(ds)}
            for line in open(ROOT / "study" / "eval" / system / f"{ds}_predictions.jsonl", encoding="utf-8"):
                r = json.loads(line)
                gold = r["gold"]
                items.append({"id": f"{system}__{r['id']}".replace("/", "_"), "q": r["question"],
                              "ref": refs[r["id"]]["reference"],
                              "gold": str(int(gold)) if float(gold).is_integer() else str(gold),
                              "steps": split_steps(r["completion"])})
    return items


def get_items(args):
    if args.set in ("calib", "audit"):
        return audit_items(args.set, args.audit_dir)
    return full_items(args.systems)


# ----------------------------------------------------------------------------------- helpers
def parse_message(msg):
    if msg.stop_reason == "refusal":
        return {"error": "refusal"}
    text = next((b.text for b in msg.content if b.type == "text"), "")
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {"error": f"bad_json ({msg.stop_reason})"}


def usage_cost(model, usage, batch):
    pin, pout = PRICES[model]
    cost = (usage["input_tokens"] * pin + usage["output_tokens"] * pout) / 1e6
    return cost / 2 if batch else cost


def usage_dict(u):
    return {"input_tokens": u.input_tokens, "output_tokens": u.output_tokens}


def run_dir(args):
    d = OUT / args.model / (args.set + args.audit_dir.removeprefix("audit") if args.set != "full"
                            else f"full_{'_'.join(args.systems)}")
    d.mkdir(parents=True, exist_ok=True)
    return d


# ----------------------------------------------------------------------------------- commands
def pilot(args, client):
    items = get_items(args)[: args.n]
    rows, total = [], 0.0
    for it in items:
        msg = client.messages.create(**params(args.model, it, args.effort))
        u = usage_dict(msg.usage)
        cost = usage_cost(args.model, u, batch=False)
        total += cost
        rows.append({"id": it["id"], "verdict": parse_message(msg), "usage": u})
        print(it["id"], rows[-1]["verdict"].get("score"), u, f"${cost:.5f}")
    d = run_dir(args)
    with open(d / "pilot.jsonl", "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    per = total / max(1, len(rows))
    print(f"pilot: {len(rows)} items, ${total:.4f} at standard rate, ${per:.5f}/item "
          f"(batch ~${per / 2:.5f}/item)")


def submit(args, client):
    items = get_items(args)
    d = run_dir(args)
    done = set()
    if (d / "results.jsonl").exists():
        done = {json.loads(l)["id"] for l in open(d / "results.jsonl", encoding="utf-8")}
    todo = [it for it in items if it["id"] not in done]
    if not todo:
        print("nothing to submit")
        return
    ids = {}
    batches = []
    for start in range(0, len(todo), 50000):
        chunk = todo[start:start + 50000]
        reqs = []
        for k, it in enumerate(chunk, start):
            cid = f"r{k}"
            ids[cid] = it["id"]
            reqs.append(Request(custom_id=cid, params=params(args.model, it, args.effort)))
        b = client.messages.batches.create(requests=reqs)
        batches.append(b.id)
        print("submitted", b.id, len(reqs), "requests")
    (d / "batch.json").write_text(json.dumps({"batches": batches, "ids": ids, "effort": args.effort,
                                              "prompt": PROMPT_FILE.read_text(encoding="utf-8"),
                                              "submitted": time.strftime("%Y-%m-%d %H:%M")}, indent=1))


def collect(args, client):
    d = run_dir(args)
    meta = json.loads((d / "batch.json").read_text())
    for bid in meta["batches"]:
        while (b := client.messages.batches.retrieve(bid)).processing_status != "ended":
            print(bid, b.processing_status, b.request_counts)
            time.sleep(60)
    total, n, failed = 0.0, 0, 0
    with open(d / "results.jsonl", "a", encoding="utf-8") as f:
        for bid in meta["batches"]:
            for res in client.messages.batches.results(bid):
                if res.result.type != "succeeded":
                    failed += 1
                    continue
                msg = res.result.message
                u = usage_dict(msg.usage)
                total += usage_cost(args.model, u, batch=True)
                n += 1
                f.write(json.dumps({"id": meta["ids"][res.custom_id], "verdict": parse_message(msg), "usage": u,
                                    "model": args.model}) + "\n")
    print(f"collected {n} results, {failed} not succeeded (rerun submit to retry them); cost ${total:.4f}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("command", choices=["pilot", "submit", "collect"])
    p.add_argument("--model", default="claude-haiku-5-5", choices=list(PRICES))
    p.add_argument("--set", default="calib", choices=["calib", "audit", "full"])
    p.add_argument("--systems", nargs="*", default=["baseline"])
    p.add_argument("--audit_dir", default="audit", help="study/<audit_dir>/audit_page.html; audit_b for Part B")
    p.add_argument("--effort", default="medium", choices=["low", "medium", "high"])
    p.add_argument("--n", type=int, default=20)
    a = p.parse_args()
    # keys not scoped to a workspace must name one on every request
    ws = os.environ.get("ANTHROPIC_WORKSPACE_ID")
    c = anthropic.Anthropic(default_headers={"anthropic-workspace-id": ws} if ws else None)
    {"pilot": pilot, "submit": submit, "collect": collect}[a.command](a, c)
