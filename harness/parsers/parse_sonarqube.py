#!/usr/bin/env python3
"""Parse a SonarQube api/issues/search response into issue records (D-003).

Unlike the other three analysers, SonarQube writes no report file. The
scanner uploads to the server and the findings are fetched from
api/issues/search, so the input here is the saved JSON response rather
than a report (D-013).

Two behaviours of that endpoint are handled. It returns issues from
earlier scans of the same project, including ones the server has since
closed, so only records whose issueStatus is OPEN are kept; the raw
response is stored unfiltered so the filtering is auditable. And a
closed issue may carry no line at all, which is why `line` is nullable
in docs/issue-record.md.

`native_severity` carries the `severity` field exactly as emitted, one
of INFO, MINOR, MAJOR, CRITICAL or BLOCKER in upper case. The mapping
to the common scale, including D-012's decision to send CRITICAL to
blocker, is applied downstream.

`component` is a server-side key of the form <project>:<path>, so the
file name is taken from the last path segment.

Usage:
    python3 harness/parsers/parse_sonarqube.py \
        --response fixtures/runs/2026-12-16/sonarqube.json --model fixtures
"""

import argparse
import json
import pathlib
import sys


def parse(response_path, model):
    """Return (records, problems, skipped)."""
    body = json.loads(pathlib.Path(response_path).read_text())
    issues = body.get("issues", [])

    problems = []
    total = body.get("total")
    if total is not None and total > len(issues):
        problems.append({
            "kind": "incomplete_response",
            "total": total,
            "returned": len(issues),
            "note": "the response is paginated and later pages are missing",
        })

    records = []
    skipped = 0
    for i in issues:
        if i.get("issueStatus") != "OPEN":
            skipped += 1
            continue
        component = i.get("component", "")
        name = component.rsplit("/", 1)[-1] if component else None
        line = i.get("line")
        records.append({
            "task_id": pathlib.PurePath(name).stem if name else None,
            "model": model,
            "tool": "sonarqube",
            "file": name,
            "rule": i.get("rule"),
            "native_severity": i.get("severity"),
            "confidence": None,
            "line": int(line) if line is not None else None,
            "message": i.get("message"),
        })

    return records, problems, skipped


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--response", required=True)
    ap.add_argument("--model", required=True,
                    help="model key, written to every record")
    ap.add_argument("--out", help="JSONL output path; stdout if omitted")
    args = ap.parse_args()

    path = pathlib.Path(args.response)
    if not path.is_file():
        sys.exit(f"{path} is not a file")

    records, problems, skipped = parse(path, args.model)

    for p in problems:
        print(f"WARNING {p}", file=sys.stderr)

    summary = f"{len(records)} records, {skipped} not open"
    if args.out:
        out = pathlib.Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open("w") as fh:
            for r in records:
                fh.write(json.dumps(r) + "\n")
        print(f"{summary} -> {args.out}")
    else:
        for r in records:
            print(json.dumps(r))
        print(summary, file=sys.stderr)


if __name__ == "__main__":
    main()