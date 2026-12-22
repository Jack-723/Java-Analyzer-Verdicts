#!/usr/bin/env python3
"""Compile gate (D-004).

Compiles every generated class with javac and records the outcome per
task-model pair. Nothing is repaired: a class that does not compile is
recorded as a failure and kept.

Each class is compiled into its own output directory, so a secondary
class that two tasks happen to name the same thing cannot collide, and
SpotBugs gets a clean per-class bytecode tree later.

Layout expected under --src is one directory per model, each holding
Task<NNNN>.java. A --src with no subdirectories is treated as a single
unnamed group, which is how the fixtures are compiled.

Usage:
    python3 harness/compile_gate.py --src generated --out classes \\
        --results results/compile.jsonl
    python3 harness/compile_gate.py --src fixtures/src --out /tmp/fx \\
        --results /tmp/fx-compile.jsonl
"""

import argparse
import json
import pathlib
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent


def groups(src):
    """Yield (group_name, [java files]). One group per model directory."""
    subdirs = sorted(d for d in src.iterdir() if d.is_dir())
    if subdirs:
        for d in subdirs:
            files = sorted(d.glob("*.java"))
            if files:
                yield d.name, files
    else:
        yield src.name, sorted(src.glob("*.java"))


def compile_one(java_file, outdir):
    outdir.mkdir(parents=True, exist_ok=True)
    started = time.time()
    proc = subprocess.run(
        ["javac", "-encoding", "UTF-8", "-d", str(outdir), str(java_file)],
        capture_output=True,
        text=True,
    )
    return {
        "compiled": proc.returncode == 0,
        "returncode": proc.returncode,
        "stderr": proc.stderr.strip(),
        "seconds": round(time.time() - started, 2),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default="generated")
    ap.add_argument("--out", default="classes")
    ap.add_argument("--results", default="results/compile.jsonl")
    args = ap.parse_args()

    src = ROOT / args.src
    if not src.is_dir():
        sys.exit(f"{src} is not a directory")

    results_path = ROOT / args.results
    results_path.parent.mkdir(parents=True, exist_ok=True)
    if results_path.exists():
        sys.exit(f"{results_path} already exists, move or delete it first")

    passed = failed = 0
    with results_path.open("w") as log:
        for group, files in groups(src):
            for f in files:
                name = f.stem
                rec = {
                    "model": group,
                    "task_id": name,
                    "source": str(f.relative_to(ROOT)),
                }
                rec.update(compile_one(f, ROOT / args.out / group / name))
                log.write(json.dumps(rec) + "\n")
                log.flush()
                if rec["compiled"]:
                    passed += 1
                else:
                    failed += 1
                    print(f"FAIL {group}/{name}")
                    print("     " + rec["stderr"].splitlines()[0])

    print(f"{passed} compiled, {failed} failed -> {args.results}")


if __name__ == "__main__":
    main()