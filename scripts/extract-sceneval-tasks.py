#!/usr/bin/env python3
"""Extract ScenEval original-task prompts into one JSONL file."""
import json, os, signal

ROOT = os.path.expanduser("~/Desktop/CAPSTONE PROJECT/corpus-check/repo/Raw Data")
OUT  = os.path.expanduser("~/IE-CAPSTONE/Java-Analyzer-Verdicts/data/sceneval-tasks.jsonl")
NEED = {"NumberOfParaphrases.txt", "task.txt", "methodSignatures.txt"}
READ_TIMEOUT = 5

def _alarm(signum, frame):
    raise TimeoutError("timed out")
signal.signal(signal.SIGALRM, _alarm)

def guarded(fn, *args):
    signal.alarm(READ_TIMEOUT)
    try:
        return fn(*args)
    finally:
        signal.alarm(0)

def listdir(p):
    try:    return guarded(os.listdir, p)
    except (OSError, TimeoutError): return []

def readfile(p):
    try:    return guarded(lambda: open(p, encoding="utf-8", errors="replace").read())
    except (OSError, TimeoutError): return None

os.makedirs(os.path.dirname(OUT), exist_ok=True)
seen, written, stuck = set(), 0, 0
with open(OUT, "w") as out:
    for model in sorted(listdir(ROOT)):
        if not os.path.isdir(os.path.join(ROOT, model)): continue
        for metric in sorted(listdir(os.path.join(ROOT, model))):
            mp = os.path.join(ROOT, model, metric)
            if not os.path.isdir(mp): continue
            for test in sorted(listdir(mp)):
                tp = os.path.join(mp, test)
                if not os.path.isdir(tp): continue
                for uuid in sorted(listdir(tp)):
                    up = os.path.join(tp, uuid)
                    if uuid in seen or not os.path.isdir(up): continue
                    if not NEED <= set(listdir(up)): continue
                    task = readfile(os.path.join(up, "task.txt"))
                    sig  = readfile(os.path.join(up, "methodSignatures.txt"))
                    if task is None or sig is None:
                        stuck += 1
                        continue
                    seen.add(uuid)
                    out.write(json.dumps({"uuid": uuid, "source_model_dir": model,
                        "source_metric_dir": metric, "source_test": test,
                        "task": task, "signatures": sig}) + "\n")
                    written += 1
            print(f"{model}/{metric:<22} written={written} unreadable={stuck}", flush=True)
print(f"\ndone. tasks={written} unreadable={stuck} -> {OUT}")