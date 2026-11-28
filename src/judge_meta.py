"""LLM judge on Meta's Model API (Muse models), same prompt, schema and items as src/judge.py.

  python -m src.judge_meta --model muse-wonder-1.0 --set calib            # needs MODEL_API_KEY
  python -m src.judge_meta --model muse-wonder-1.0 --set audit --workers 8

Results: study/judge/<model>/<set>/results.jsonl (same line format as src/judge.py). Finished ids are skipped,
so an interrupted run can be restarted. Meta has no batch API, so calls are made live in parallel.
"""
import argparse
import json
import os
import random
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import httpx

from src.judge import OUT, PROMPT_FILE, SCHEMA, audit_items, full_items, user_message

URL = "https://api.meta.ai/v1/chat/completions"
PRICES = {  # USD per million tokens (input, output), standard mode
    "muse-wonder-1.0": (4.00, 20.00), "muse-spark-1.3": (1.25, 4.25), "muse-ember-1.0": (0.10, 0.50)}


def call(client, model, item, retries=6):
    body = {"model": model,
            "messages": [{"role": "system", "content": PROMPT_FILE.read_text(encoding="utf-8")},
                         {"role": "user", "content": user_message(item["q"], item["ref"], item["gold"], item["steps"])}],
            "response_format": {"type": "json_schema",
                                "json_schema": {"name": "reasoning_grade", "schema": SCHEMA, "strict": True}}}
    for attempt in range(retries):
        r = client.post(URL, json=body)
        if r.status_code in (429, 500, 502, 503, 504):
            wait = float(r.headers.get("retry-after", 0)) or min(60, 2 ** attempt + random.random())
            time.sleep(wait)
            continue
        r.raise_for_status()
        data = r.json()
        text = data["choices"][0]["message"].get("content") or ""
        try:
            verdict = json.loads(text)
        except json.JSONDecodeError:
            verdict = {"error": f"bad_json ({data['choices'][0].get('finish_reason')})"}
        u = data.get("usage", {})
        return {"id": item["id"], "verdict": verdict, "model": model,
                "usage": {"input_tokens": u.get("prompt_tokens", 0), "output_tokens": u.get("completion_tokens", 0)}}
    raise RuntimeError(f"{item['id']}: gave up after {retries} retries")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--model", default="muse-wonder-1.0", choices=list(PRICES))
    p.add_argument("--set", default="calib", choices=["calib", "audit", "full"])
    p.add_argument("--systems", nargs="*", default=["baseline"])
    p.add_argument("--audit_dir", default="audit", help="study/<audit_dir>/audit_page.html; audit_b for Part B")
    p.add_argument("--workers", type=int, default=8)
    p.add_argument("--limit", type=int, default=0, help="only the first N items (0 = all)")
    a = p.parse_args()

    items = audit_items(a.set, a.audit_dir) if a.set in ("calib", "audit") else full_items(a.systems)
    if a.limit:
        items = items[: a.limit]
    d = OUT / a.model / (a.set + a.audit_dir.removeprefix("audit") if a.set != "full" else f"full_{'_'.join(a.systems)}")
    d.mkdir(parents=True, exist_ok=True)
    out = d / "results.jsonl"
    done = {json.loads(l)["id"] for l in open(out, encoding="utf-8")} if out.exists() else set()
    todo = [it for it in items if it["id"] not in done]
    print(f"{len(todo)} to grade ({len(done)} already done) with {a.model}")

    pin, pout = PRICES[a.model]
    cost = 0.0
    headers = {"Authorization": f"Bearer {os.environ['MODEL_API_KEY']}"}
    with httpx.Client(headers=headers, timeout=300) as client, open(out, "a", encoding="utf-8") as f, \
            ThreadPoolExecutor(a.workers) as pool:
        futs = {pool.submit(call, client, a.model, it): it["id"] for it in todo}
        for n, fut in enumerate(as_completed(futs), 1):
            try:
                row = fut.result()
            except Exception as e:  # keep going; the item is retried on the next run
                print("FAILED", futs[fut], e)
                continue
            f.write(json.dumps(row) + "\n")
            f.flush()
            u = row["usage"]
            cost += (u["input_tokens"] * pin + u["output_tokens"] * pout) / 1e6
            print(f"[{n}/{len(todo)}] {row['id']} score={row['verdict'].get('score')} ${cost:.3f}")
    print(f"done; cost this run ${cost:.3f}")


if __name__ == "__main__":
    main()
