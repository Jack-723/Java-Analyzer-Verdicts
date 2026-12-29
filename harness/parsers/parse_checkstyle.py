#!/usr/bin/env python3
"""Parse a Checkstyle XML report into normalised issue records (D-003).

Reads a report written with `checkstyle -f xml -o <path>`.

Two differences from the PMD report are handled here. Checkstyle emits
no XML namespace, so elements are matched by bare tag name. And it
emits a file element for every file analysed, including files with no
findings, so the number of file elements is the number of files scanned
rather than the number of files with findings.

`native_severity` carries Checkstyle's `severity` attribute exactly as
emitted, one of info, warning or error in lower case. Under
rulesets/checkstyle-capstone.xml every finding is a warning (D-009);
the field is still read from the attribute rather than hardcoded, so a
configuration change would show up in the data instead of being masked.

`rule` carries the `source` attribute unmodified, which is the fully
qualified check class, for example
com.puppycrawl.tools.checkstyle.checks.blocks.EmptyCatchBlockCheck. The
short name is derivable from it, and keeping the full string is what the
schema in docs/issue-record.md asks for.

Usage:
    python3 harness/parsers/parse_checkstyle.py \
        --report fixtures/runs/2026-12-16/checkstyle.xml --model fixtures
"""

import argparse
import json
import pathlib
import sys
import xml.etree.ElementTree as ET


def parse(report_path, model):
    """Return (records, problems, files_scanned)."""
    root = ET.parse(report_path).getroot()
    files = root.findall("file")

    records = []
    for f in files:
        name = pathlib.PurePath(f.get("name")).name
        task_id = pathlib.PurePath(name).stem
        for e in f.findall("error"):
            line = e.get("line")
            records.append({
                "task_id": task_id,
                "model": model,
                "tool": "checkstyle",
                "file": name,
                "rule": e.get("source"),
                "native_severity": e.get("severity"),
                "confidence": None,
                "line": int(line) if line else None,
                "message": e.get("message"),
            })

    # Checkstyle reports a file it could not parse as an exception
    # element. None has been observed in this project; it is surfaced
    # rather than ignored so that a silent gap cannot occur.
    problems = [{"kind": "exception", "text": (e.text or "").strip()}
                for e in root.iter("exception")]

    return records, problems, len(files)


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

    records, problems, scanned = parse(path, args.model)

    for p in problems:
        print(f"WARNING {p}", file=sys.stderr)

    if args.out:
        out = pathlib.Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open("w") as fh:
            for r in records:
                fh.write(json.dumps(r) + "\n")
        print(f"{len(records)} records from {scanned} files -> {args.out}")
    else:
        for r in records:
            print(json.dumps(r))
        print(f"{len(records)} records from {scanned} files", file=sys.stderr)


if __name__ == "__main__":
    main()