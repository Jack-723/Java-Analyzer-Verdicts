# Expected fixture results

What each analyser is expected to report for each fixture, recorded
before the analysers were run. Deviations are investigated and the
reason recorded rather than the expectation quietly amended.

Analysers: PMD 7.30.0 (rulesets/pmd-capstone.xml), Checkstyle 14.5.0
(rulesets/checkstyle-capstone.xml), SpotBugs 4.10.5 (-low, default
effort).

Observed columns recorded 8 December 2026. Predictions were written
before each run and are left unedited. Fourteen of fifteen
analyser-level predictions matched; the one miss is explained under
BrokenNullCheck.java.

## EmptyCatch.java

Deliberate defect: a catch block with no body.

| analyser | predicted | observed |
|---|---|---|
| PMD | EmptyCatchBlock | EmptyCatchBlock, line 6, `priority="3"` |
| Checkstyle | EmptyCatchBlockCheck | EmptyCatchBlockCheck, line 6, `severity="warning"` |
| SpotBugs | nothing | nothing |

## UnusedField.java

Deliberate defect: a private field that is never read.

| analyser | predicted | observed |
|---|---|---|
| PMD | UnusedPrivateField | UnusedPrivateField, line 3, `priority="3"` |
| Checkstyle | nothing | nothing |
| SpotBugs | URF_UNREAD_FIELD | URF_UNREAD_FIELD, `rank="18"`, `priority="2"` |

## Clean.java

No deliberate defects.

| analyser | predicted | observed |
|---|---|---|
| PMD | nothing | nothing |
| Checkstyle | nothing | nothing |
| SpotBugs | nothing | nothing |

## EqualsNull.java

Deliberate defect: equals called with a null argument.

| analyser | predicted | observed |
|---|---|---|
| PMD | EqualsNull, priority 1 | EqualsNull, line 4, `priority="1"` |
| Checkstyle | nothing | nothing |
| SpotBugs | EC_NULL_ARG, rank unknown | EC_NULL_ARG, `rank="9"`, `priority="2"`, CORRECTNESS |

Purpose: produce a finding that maps to blocker (4), so a fixture
exists that fails the loose threshold as well as baseline and strict.

This fixture turned out to be the clearest case of severity
disagreement in the set. Both PMD and SpotBugs detect the same defect
on the same line, and the mapping sends them to different severities:
PMD priority 1 to blocker (4), SpotBugs rank 9 to major (3). At the
loose threshold of 4, PMD fails the class and SpotBugs passes it.

## BrokenNullCheck.java

Deliberate defect: a null check joined with `||` instead of `&&`, so
the dereference is reached precisely when the value is null.

| analyser | predicted | observed |
|---|---|---|
| PMD | BrokenNullCheck, priority 2 | BrokenNullCheck, line 4, `priority="2"` |
| Checkstyle | nothing | nothing |
| SpotBugs | nothing | NP_ALWAYS_NULL `rank="5"` `priority="1"` CORRECTNESS, and NP_LOAD_OF_KNOWN_NULL_VALUE `rank="19"` `priority="3"` STYLE |

Purpose: produce a finding that maps to major (3), which fails
baseline and strict but passes loose. With EqualsNull above, the three
thresholds are then distinguishable from one another.

The SpotBugs prediction was wrong. It was made on the assumption that
nullness here is parameter-dependent and unannotated, and therefore
invisible to SpotBugs. That assumption was mistaken: the branch
condition establishes the nullness itself, because on the path where
`value != null` evaluates false the value is known null and is then
dereferenced. SpotBugs reports this at its highest confidence.

Two consequences for the harness. SpotBugs returns two findings for
one defect, in different categories and at ranks that map to major
and info respectively. The gate verdict is unaffected because it
takes the maximum severity, but a count-based disagreement measure
would record SpotBugs as finding twice as many problems as exist, so
the treatment of duplicate findings per defect must be decided before
the parsers are written.

Second, NP_LOAD_OF_KNOWN_NULL_VALUE arrives at `priority="3"`, which
the default SpotBugs confidence threshold suppresses. It is visible
only under `-low`. This is the first finding in the fixture set where
the flag changes the output, and it supersedes the uncommitted
Junk.java exploration as the evidence for D-006.

## WontCompile.java

Does not compile. Exercises the compile gate in D-004 rather than any
rule.

Predicted: `javac` rejects it with an incompatible types error. The
harness records a compile failure for the class and skips all four
analysers, rather than running them and recording the resulting zero
findings as a clean pass.

Observed: `javac` rejected it as predicted, with "incompatible types:
String cannot be converted to int" at line 4. PMD and Checkstyle were
nevertheless run against the whole fixture directory to establish what
would happen without the gate. PMD reported UnusedLocalVariable at
`priority="3"`, Checkstyle reported nothing, and SpotBugs had no
bytecode to read. Without the compile gate this class would therefore
be recorded as one minor PMD finding and clean passes from the other
analysers, which is a fabricated agreement on a file that does not
build.

PMD's finding is also unrelated to the reason the file fails to
compile. The assignment is syntactically valid and fails only type
checking, which PMD does not perform, so PMD reports the variable as
unused rather than as mistyped.

## Threshold coverage

With the six fixtures above, each threshold in
config/severity-mapping.yaml is exercised and each produces
disagreement between analysers.

- Loose (fail on blocker only): EqualsNull.java fails under PMD and
  passes under SpotBugs and Checkstyle.
- Baseline (fail on major and above): EqualsNull.java and
  BrokenNullCheck.java fail under PMD and SpotBugs and pass under
  Checkstyle.
- Strict (fail on minor and above): EmptyCatch.java and
  UnusedField.java fail under PMD and pass under SpotBugs.

Clean.java passes under all analysers at all three thresholds.
Checkstyle has no severity mapping yet, so its verdicts above are
based on the presence or absence of findings and will need revisiting
once that section of the mapping is filled in.