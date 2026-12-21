#!/usr/bin/env python3
"""Generate Java classes from the pilot task list.

Reads config/models.yaml and data/pilot-tasks.jsonl, sends one prompt per
task per model, applies the D-017 extraction rule and writes the result to
generated/<model_key>/Task<NNNN>.java.

Every call is logged to generated/<model_key>/responses.jsonl with the
model id the provider returned, which is what D-018 requires.

Usage:
    python3 harness/generate.py --tasks data/pilot-tasks.jsonl
    python3 harness/generate.py --only Task0001            # one task
    python3 harness/generate.py --only Task0001 --models claude-haiku-5-5
"""

import argparse
import json
import os
import pathlib
import re
import sys
import time
import urllib.error
import urllib.request

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
PROMPT_SUFFIX = (
    "\n\nName the public class {class_name}. "
    "Return the complete Java source in a single fenced code block tagged java."
)


# ---------------------------------------------------------------- prompt

def build_prompt(task):
    """D-015 as amended: methodSignatures.txt alone, literal \\n converted."""
    body = task["signatures"].replace("\\n", "\n")
    return body + PROMPT_SUFFIX.format(class_name=task["class_name"])


# ------------------------------------------------------------- providers

def post(url, payload, headers, timeout=180):
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode(),
        headers={"content-type": "application/json", **headers},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def call_anthropic(api_id, prompt, settings):
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        sys.exit("ANTHROPIC_API_KEY is not set")
    body = post(
        "https://api.anthropic.com/v1/messages",
        {
            "model": api_id,
            "max_tokens": settings["max_output_tokens"],
            "messages": [{"role": "user", "content": prompt}],
        },
        {"x-api-key": key, "anthropic-version": "2023-06-01"},
    )
    text = "".join(b.get("text", "") for b in body.get("content", []))
    return {
        "text": text,
        "model_returned": body.get("model"),
        "stop_reason": body.get("stop_reason"),
        "usage": body.get("usage"),
    }


def call_openai(api_id, prompt, settings):
    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        sys.exit("OPENAI_API_KEY is not set")
    body = post(
        "https://api.openai.com/v1/chat/completions",
        {
            "model": api_id,
            "max_completion_tokens": settings["max_output_tokens"],
            "messages": [{"role": "user", "content": prompt}],
        },
        {"authorization": f"Bearer {key}"},
    )
    choice = body["choices"][0]
    return {
        "text": choice["message"].get("content") or "",
        "model_returned": body.get("model"),
        "stop_reason": choice.get("finish_reason"),
        "usage": body.get("usage"),
    }


CALLERS = {"anthropic": call_anthropic, "openai": call_openai}


# ------------------------------------------------------------ extraction

FENCE = re.compile(r"```[ \t]*java[ \t]*\r?\n(.*?)```", re.DOTALL | re.IGNORECASE)
BARE_START = ("package", "import", "public class", "class")


def extract(text, class_name):
    """D-017. Returns (code, None) or (None, reason)."""
    blocks = FENCE.findall(text)
    if len(blocks) == 1:
        return blocks[0], None
    if len(blocks) > 1:
        needle = f"public class {class_name}"
        hits = [b for b in blocks if needle in b]
        if len(hits) == 1:
            return hits[0], None
        return None, "multiple_blocks_no_unique_match"
    first = next((ln for ln in text.splitlines() if ln.strip()), "")
    if first.lstrip().startswith(BARE_START):
        return text, None
    return None, "no_java_block"


# ------------------------------------------------------------------ main

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tasks", default="data/pilot-tasks.jsonl")
    ap.add_argument("--models", nargs="*", help="model keys; default all four")
    ap.add_argument("--only", nargs="*", help="class names, e.g. Task0001")
    ap.add_argument("--out", default="generated")
    args = ap.parse_args()

    cfg = yaml.safe_load((ROOT / "config" / "models.yaml").read_text())
    settings = cfg["settings"]
    models = cfg["models"]
    if args.models:
        models = [m for m in models if m["key"] in args.models]
        if not models:
            sys.exit("no model matched --models")

    tasks = [json.loads(l) for l in (ROOT / args.tasks).open()]
    if args.only:
        tasks = [t for t in tasks if t["class_name"] in args.only]
        if not tasks:
            sys.exit("no task matched --only")

    for m in models:
        outdir = ROOT / args.out / m["key"]
        outdir.mkdir(parents=True, exist_ok=True)
        log = (outdir / "responses.jsonl").open("a")
        caller = CALLERS[m["provider"]]

        for t in tasks:
            name = t["class_name"]
            prompt = build_prompt(t)
            rec = {
                "class_name": name,
                "uuid": t["uuid"],
                "model_key": m["key"],
                "model_requested": m["api_id"],
                "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            }

            # D-017: transport failures retried once, nothing else retried.
            resp = None
            for attempt in (1, 2):
                try:
                    resp = caller(m["api_id"], prompt, settings)
                    break
                except urllib.error.HTTPError as e:
                    detail = e.read().decode()[:500]
                    if e.code >= 500 and attempt == 1:
                        time.sleep(3)
                        continue
                    rec["failure"] = "transport"
                    rec["error"] = f"HTTP {e.code}: {detail}"
                    break
                except Exception as e:
                    if attempt == 1:
                        time.sleep(3)
                        continue
                    rec["failure"] = "transport"
                    rec["error"] = repr(e)
                    break

            if resp is None:
                print(f"{m['key']} {name}: {rec.get('error')}")
                log.write(json.dumps(rec) + "\n")
                continue

            rec["model_returned"] = resp["model_returned"]
            rec["stop_reason"] = resp["stop_reason"]
            rec["usage"] = resp["usage"]
            rec["response"] = resp["text"]

            code, reason = extract(resp["text"], name)
            if code is None:
                rec["failure"] = "extraction"
                rec["error"] = reason
            elif f"public class {name}" not in code:
                rec["failure"] = "class_name_mismatch"
                (outdir / f"{name}.java").write_text(code)
            else:
                rec["failure"] = None
                (outdir / f"{name}.java").write_text(code)

            log.write(json.dumps(rec) + "\n")
            log.flush()
            print(f"{m['key']} {name}: {rec['failure'] or 'ok'} "
                  f"({rec['model_returned']})")

        log.close()


if __name__ == "__main__":
    main()
