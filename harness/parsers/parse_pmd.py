#!/usr/bin/env python3
"""Parse a PMD XML report into normalised issue records (D-003).

Reads a report written with `pmd -f xml -r <path>`, never PMD's standard
output: docs/harness-notes.md records that PMD interleaves log messages
with the report when stdout is captured, which makes the XML invalid.

Severity is not translated here. `native_severity` carries PMD's
`priority` attribute exactly as emitted, an integer 1 to 5 where 1 is
most severe, and the mapping to the common scale is applied downstream
from config/severity-mapping.yaml.

`model` is supplied by the caller because the report does not record it.
`task_id` is taken from the stem of the file name PMD reports, which is
sound only because D-016 names every generated class Task<NNNN> after
its position in the task list.

Usage:
    python3 harness/parsers/parse_pmd.py \
        --report fixtures/runs/2026-12-16/pmd.xml --model fixtures
"""

import argparse
import json
import pathlib
import sys
import xml.etree.ElementTree as ET

NS = {"pmd": "http://pmd.sourceforge.net/report/2.0.0"}


def parse(report_path, model):
    """Return (records, problems).

    problems holds any error or configerror elements. PMD reports a file
    it could not process as an error element rather than by failing, so
    these are surfaced instead of ignored.
    """
    root = ET.parse(report_path).getroot()
    files = root.findall("pmd:file", NS)
    if not files and root.findall("file"):
        sys.exit("report carries no namespace; the PMD version may have changed")

    records = []
    for f in files:
        name = pathlib.PurePath(f.get("name")).name
        task_id = pathlib.PurePath(name).stem
        for v in f.findall("pmd:violation", NS):
            beginline = v.get("beginline")
            records.append({
                "task_id": task_id,
                "model": model,
                "tool": "pmd",
                "file": name,
                "rule": v.get("rule"),
                "native_severity": int(v.get("priority")),
                "confidence": None,
                "line": int(beginline) if beginline else None,
                "message": (v.text or "").strip(),
            })

    problems = []
    for tag in ("error", "configerror"):
        for e in root.findall(f"pmd:{tag}", NS):
            problems.append({"kind": tag, **e.attrib})

    return records, problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", required=True)
    ap.add_argument("--model", required=True,
                    help="model key, written to every record")
    ap.add_argument("--out", help="JSONL output path; stdout if omitted")
    args = ap.parse_args()

    path = pathlib.Path(args.report)
    if not path.is_file():
        sys.exit(f"{path} is not a file")

    records, problems = parse(path, args.model)

    for p in problems:
        print(f"WARNING {p}", file=sys.stderr)

    if args.out:
        out = pathlib.Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open("w") as fh:
            for r in records:
                fh.write(json.dumps(r) + "\n")
        print(f"{len(records)} records -> {args.out}")
    else:
        for r in records:
            print(json.dumps(r))


if __name__ == "__main__":
    main()