#!/usr/bin/env python3
"""Parse a SpotBugs XML report into normalised issue records (D-003).

Reads a report written with `spotbugs -xml -low -output <path>` over
compiled bytecode, which D-004 requires.

The trap this parser exists to avoid is that SpotBugs' two numeric
attributes mean different things. `rank` is the severity, an integer 1
to 20 where 1 is most severe, and goes to `native_severity`. `priority`
is the confidence, an integer 1 to 3 where 1 is highest, and goes to
`confidence`. Putting priority in the severity field would silently map
confidence onto the common scale, which is what docs/issue-record.md
warns about.

A BugInstance carries several SourceLine elements: one inside Class
spanning the whole class, one inside Method, and one or more directly
under the instance marking where the finding actually is. The direct
child flagged primary is the finding's own line and is the one taken
here; the Class element's span is used only as a fallback.

The message is LongMessage rather than ShortMessage, since ShortMessage
is the bug pattern's generic name and carries no information the `rule`
field does not already hold.

Usage:
    python3 harness/parsers/parse_spotbugs.py \
        --report fixtures/runs/2026-12-16/spotbugs.xml --model fixtures
"""

import argparse
import json
import pathlib
import sys
import xml.etree.ElementTree as ET


def _source(instance):
    """Return (sourcefile, line) for a BugInstance."""
    for sl in instance.findall("SourceLine"):
        if sl.get("primary") == "true":
            return sl.get("sourcefile"), sl.get("start")
    for sl in instance.findall("SourceLine"):
        return sl.get("sourcefile"), sl.get("start")
    cls = instance.find("Class/SourceLine")
    if cls is not None:
        return cls.get("sourcefile"), cls.get("start")
    return None, None


def parse(report_path, model):
    """Return (records, problems, files_scanned)."""
    root = ET.parse(report_path).getroot()

    records = []
    for b in root.findall("BugInstance"):
        sourcefile, line = _source(b)
        name = pathlib.PurePath(sourcefile).name if sourcefile else None
        long_message = b.findtext("LongMessage", "").strip()
        records.append({
            "task_id": pathlib.PurePath(name).stem if name else None,
            "model": model,
            "tool": "spotbugs",
            "file": name,
            "rule": b.get("type"),
            "native_severity": int(b.get("rank")),
            "confidence": int(b.get("priority")),
            "line": int(line) if line else None,
            "message": long_message,
        })

    # SpotBugs records analysis failures and classes it could not
    # resolve in an Errors element rather than by failing. Both are
    # surfaced: a missing class means detectors were skipped.
    problems = []
    errors = root.find("Errors")
    if errors is not None:
        for key in ("errors", "missingClasses"):
            if int(errors.get(key, 0)) > 0:
                problems.append({"kind": key, "count": errors.get(key)})

    scanned = len(root.findall("FindBugsSummary/FileStats"))

    return records, problems, scanned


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