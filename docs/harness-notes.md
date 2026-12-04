# Harness notes

Observed behaviours of the analysers that constrain how the harness
invokes or parses them. Not decisions; no alternatives were weighed.

**PMD interleaves log output with the XML report.** Running PMD with
`-f xml` and no output file writes warnings into the middle of the
report on standard output, splitting attributes and producing invalid
XML. Observed 4 December 2026 with pmd 7.30.0. The harness always
writes PMD output to a file with `-r` and parses the file.

**A PMD ruleset that fails to load does not fail the run.** When given
an unresolvable ruleset path, PMD prints an error, reports "Found no
violations" and exits. A zero-finding result is therefore
indistinguishable from a configuration failure. The harness treats any
analyser error output as a hard stop rather than a clean result.

**SpotBugs requires compiled bytecode.** SpotBugs analyses `.class`
files, not source, so every class must pass `javac` before it can be
analysed. This is the operational reason for the compile gate in D-004.