#!/usr/bin/env python3
"""Select the pilot task subset."""
import json, random

SRC  = "data/sceneval-tasks.jsonl"
OUT  = "data/pilot-tasks.jsonl"
SEED = 20261224
N    = 20

tasks = [json.loads(l) for l in open(SRC)]
tasks.sort(key=lambda t: t["uuid"])
picked = random.Random(SEED).sample(tasks, N)
picked.sort(key=lambda t: t["uuid"])

with open(OUT, "w") as f:
    for i, t in enumerate(picked, 1):
        t["class_name"] = f"Task{i:04d}"
        f.write(json.dumps(t) + "\n")
print(f"wrote {len(picked)} tasks to {OUT}")