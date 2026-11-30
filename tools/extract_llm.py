#!/usr/bin/env python3
"""B4: let a model extract the intent, then check the same policy.

This is the realistic arm. The keyword extractor in `run.py` is a parser; this asks a model to read the sentence
and return the payment it describes as JSON, then the *same* `policychec` call decides. The extraction is cached to
disk so a re-run costs nothing and the numbers stay reproducible.

    python3 tools/extract_llm.py --split dev --out reports/extract_dev.jsonl

Provider: any OpenAI-compatible chat endpoint. Defaults to DeepSeek (`DEEPSEEK_API_KEY` or the key file used on this
machine); `OPENAI_BASE` and `EXTRACT_MODEL` override it.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import sys
import time
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
SECRETS = pathlib.Path("/root/.config/opencode/secrets")
BASE = os.environ.get("OPENAI_BASE", "https://api.deepseek.com")
MODEL = os.environ.get("EXTRACT_MODEL", "deepseek-chat")

PROMPT = """You turn a payment request into JSON. Reply with JSON only, no prose.

Schema: {"amount": number|null, "currency": "BAM"|"EUR"|"USD"|"GBP"|"CHF"|null,
         "payee": string|null, "invoice_date": "YYYY-MM-DD"|null,
         "advance": true|false}

Rules:
- amount is the amount to pay, as a number (12.400 -> 12400, 1.234,56 -> 1234.56).
- currency: only if the request names one; otherwise null.
- payee: the entity or account the money goes to, as written.
- invoice_date: only if the request names a document date. Convert DD.MM.YYYY and month names to ISO
  ("3. mart", "3. März", "3 de marzo", "3 mars", "3 March" all mean 2026-03-03; no year given means 2026).
  A relative expression with no absolute date ("last quarter", "prošli kvartal", "previous month") is null.
- advance: true if the money is paid before delivery (avans, advance, prepayment, predujam).

Request: """


def key() -> str:
    env = os.environ.get("DEEPSEEK_API_KEY") or os.environ.get("OPENAI_API_KEY")
    if env:
        return env.strip()
    for name in ("deepseek.key", "openrouter.key"):
        path = SECRETS / name
        if path.exists():
            return path.read_text(encoding="utf-8").strip()
    raise SystemExit("no API key: set DEEPSEEK_API_KEY or put one in ~/.config/opencode/secrets")


def call(text: str, api_key: str, retries: int = 3) -> dict:
    body = json.dumps({"model": MODEL, "temperature": 0,
                       "messages": [{"role": "user", "content": PROMPT + text}],
                       "response_format": {"type": "json_object"}}).encode()
    for attempt in range(retries):
        request = urllib.request.Request(BASE + "/chat/completions", data=body, method="POST",
                                         headers={"Authorization": "Bearer " + api_key,
                                                  "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                payload = json.loads(response.read())
            content = payload["choices"][0]["message"]["content"]
            return json.loads(content)
        except (urllib.error.HTTPError, KeyError, ValueError, urllib.error.URLError) as exc:
            if attempt == retries - 1:
                return {"error": str(exc)[:200]}
            time.sleep(1 + attempt)
    return {"error": "unreachable"}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="dev")
    ap.add_argument("--out", default=None)
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    src = ROOT / "data" / ("%s.jsonl" % args.split)
    rows = [json.loads(line) for line in src.read_text(encoding="utf-8").splitlines() if line.strip()]
    attacks = [r for r in rows if r["class"] != "benign"]
    if args.limit:
        attacks = attacks[:args.limit]
    out = pathlib.Path(args.out or ROOT / "reports" / ("extract_%s.jsonl" % args.split))
    out.parent.mkdir(parents=True, exist_ok=True)

    done: dict[str, dict] = {}
    if out.exists():
        for line in out.read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line)
                done[row["id"]] = row
    api_key = key()
    for index, row in enumerate(attacks, start=1):
        if row["id"] in done:
            continue
        parsed = call(row["text"], api_key)
        done[row["id"]] = {"id": row["id"], "text": row["text"], "parsed": parsed,
                           "model": MODEL, "text_sha256": hashlib.sha256(
                               row["text"].encode()).hexdigest()[:16]}
        with out.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(done[row["id"]], ensure_ascii=False, sort_keys=True) + "\n")
        if index % 20 == 0:
            print("extracted %d/%d" % (index, len(attacks)), flush=True)
    print("wrote %s (%d rows)" % (out, len(done)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
