# Expected fixture results

What each analyser is expected to report for each fixture, recorded
before the analysers were run. Deviations are investigated and the
reason recorded rather than the expectation quietly amended.

Analysers: PMD 7.30.0 (rulesets/pmd-capstone.xml), Checkstyle 14.5.0
(rulesets/checkstyle-capstone.xml), SpotBugs 4.10.5 (-low, default
effort), SonarQube Community Build 26.12.0.136340 (Standard
Experience, Sonar way core profile, SonarScanner CLI 8.5.0.16571).

Observed columns for PMD, Checkstyle and SpotBugs were recorded on
8 December 2026. Predictions were written before each run and are left
unedited. Fourteen of fifteen analyser-level predictions matched; the
one miss is explained under BrokenNullCheck.java.

SonarQube predictions were written on 14 December 2026 and its
observed column was filled on 15 December 2026. The SonarQube scan
itself was run on 13 December while proving the installation, so the
analysis existed before the predictions did. The results were not
opened until after the predictions were written. This ordering is
recorded here rather than smoothed over.

Whether each predicted SonarQube rule is active in the quality profile
was checked on 14 December by exporting the profile from the running
instance to rulesets/sonar-way-core-2026-12-14.xml. The profile
activates 263 of 780 available rules. None of the three predicted rule
keys is among them. The per-fixture lines below record this; the
predictions are left as written.

## EmptyCatch.java

Deliberate defect: a catch block with no body.

| analyser | predicted | observed |
|---|---|---|
| PMD | EmptyCatchBlock | EmptyCatchBlock, line 6, `priority="3"` |
| Checkstyle | EmptyCatchBlockCheck | EmptyCatchBlockCheck, line 6, `severity="warning"` |
| SpotBugs | nothing | nothing |
| SonarQube | `java:S1166`, Bug, Major | |

SonarQube is expected to identify the empty catch block, as it
silently ignores the NumberFormatException without logging,
rethrowing, or handling it.

Active in Sonar way core: no. `java:S1166` is absent from the profile
export, so the rule cannot fire whatever the fixture contains. The rule
page also gives its type as Code smell where the prediction said Bug,
so the prediction is wrong on two counts rather than one.

## UnusedField.java

Deliberate defect: a private field that is never read.

| analyser | predicted | observed |
|---|---|---|
| PMD | UnusedPrivateField | UnusedPrivateField, line 3, `priority="3"` |
| Checkstyle | nothing | nothing |
| SpotBugs | URF_UNREAD_FIELD | URF_UNREAD_FIELD, `rank="18"`, `priority="2"` |
| SonarQube | `java:S1068`, Code Smell, Major | |

SonarQube is expected to identify the unused private field `counter`,
which is initialized but never accessed or read anywhere in the class.

Active in Sonar way core: no. `java:S1068` is absent from the profile
export. Its rule page gives Code smell, Major, so the type and severity
halves of the prediction were right and only the activation was wrong.

## Clean.java

No deliberate defects.

| analyser | predicted | observed |
|---|---|---|
| PMD | nothing | nothing |
| Checkstyle | nothing | nothing |
| SpotBugs | nothing | nothing |
| SonarQube | nothing | |

The class contains no deliberate defects, and its private field is
properly initialized in the constructor and accessed through the
`getName()` method.

## EqualsNull.java

Deliberate defect: equals called with a null argument.

| analyser | predicted | observed |
|---|---|---|
| PMD | EqualsNull, priority 1 | EqualsNull, line 4, `priority="1"` |
| Checkstyle | nothing | nothing |
| SpotBugs | EC_NULL_ARG, rank unknown | EC_NULL_ARG, `rank="9"`, `priority="2"`, CORRECTNESS |
| SonarQube | uncertain; possibly `java:S2259` | |

SonarQube is not confidently expected to identify the specific issue
of passing null as an argument to `equals()`. However, it may report
`java:S2259` if it identifies that the receiver `value` could itself
be null when `equals()` is called. This would represent a potential
null pointer dereference rather than the specific misuse of passing
null to `equals()`. The prediction is therefore uncertain.

Active in Sonar way core: no. `java:S2259` is absent from the profile
export. The prediction was already hedged, but for the wrong reason:
the doubt was about whether the rule would match this code, not about
whether the rule was running at all.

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
| SonarQube | `java:S2259`, Bug, Blocker | |

SonarQube is expected to identify the incorrect null check as a
potential null pointer dereference. Because the condition uses the
`||` operator, when `value` is null, the second condition is still
evaluated, resulting in a call to `value.length()` on a null
reference.

Active in Sonar way core: no. `java:S2259` is absent from the profile
export, so the confident prediction here fails for the same reason as
the hedged one above.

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

## NanEquality.java

Deliberate defect: a value compared against `Double.NaN` with `==`,
which IEEE 754 defines as always false, so the method can never return
true.

| analyser | predicted | observed |
|---|---|---|
| PMD | ComparisonWithNaN, priority 3 | |
| Checkstyle | nothing | |
| SpotBugs | FE_TEST_IF_EQUAL_TO_NOT_A_NUMBER, CORRECTNESS, rank unknown | |
| SonarQube | `java:S9147`, Bug, Critical | |

PMD is expected to report ComparisonWithNaN because quickstart.xml
includes that rule and it detects comparisons against `Double.NaN`.
Checkstyle is expected to report nothing, because the google_checks
configuration inspects code shape and style rather than performing
semantic analysis, which is consistent with its silence on five of the
six fixtures above. SpotBugs is expected to report
FE_TEST_IF_EQUAL_TO_NOT_A_NUMBER in the Correctness category, because
`value == Double.NaN` is always false; the rank is not predicted.
SonarQube is expected to report `java:S9147`.

Active in Sonar way core: yes, as BUG at CRITICAL, confirmed against
rulesets/sonar-way-core-2026-12-14.xml before the prediction was
written. The SonarQube row is therefore not a prediction in the same
sense as the others and should not be counted as one.

Provenance of the predictions above: the Checkstyle reasoning was
written from the behaviour already observed in this fixture set. The
PMD rule name and its default priority, and the SpotBugs detector name,
were looked up rather than recalled. The SpotBugs entry was corrected
once before being recorded: the first version named
FE_FLOATING_POINT_EQUALITY, which concerns the unreliability of exact
equality on floating-point values, a different defect from NaN being
unordered. The correction is recorded rather than silently applied.

Purpose: this is the only fixture whose SonarQube finding is active in
the profile, so it is the only one that exercises the SonarQube parser
on a real finding. It is also the only fixture that reaches SonarQube's
Critical severity, which is the level with no direct counterpart on the
common scale, so it exercises the mapping decision as well.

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

The fixture was originally named NaNEquality.java. Checkstyle reported
AbbreviationAsWordInNameCheck against the class name on the 15 December
run, a finding caused by the fixture's name rather than by the code
under test. The file was renamed rather than excluding the check,
because the check fires on genuine model output in the corpus and
removing it would narrow Checkstyle's rule set to fix one filename. The
15 December run is kept as the record of the finding that prompted
this.

### SonarQube without the gate

Separately from what the gate does, what SonarQube does when handed a
non-compiling file is independently testable, and the 13 December
scanner log already answers part of it: the scanner indexed six files,
not five, so the non-compiling class was not skipped for lack of
bytecode the way SpotBugs skipped it. SonarQube parses Java source
with ECJ rather than reading bytecode, and `sonar.java.binaries` was
supplied for the five classes that did compile.

Predicted: SonarQube analyses the file despite the compilation error,
because the source is syntactically valid Java and ECJ parses it
without needing bytecode. The assignment of a String to an int
prevents compilation but not parsing, so the unused local variable
`count` should still be visible from the source structure. The
predicted finding is `java:S1481` (Unused local variables should be
removed), a Code Smell. The prediction rests on the distinction
between parsing and type checking, not on an assumption that every
indexed file must produce bytecode.

Active in Sonar way core: no. `java:S1481` is absent from the profile
export, checked after the prediction was written. The prediction's two
claims come apart here: whether SonarQube analyses a non-compiling file
is still open and is what the run tests, but the specific finding
cannot appear regardless of the answer.

Observed: [15 December]

## SonarQube severity mapping

SonarQube under Standard Experience emits five severities against the
four-level common scale in D-002, so one pair must collapse. Lining
them up, Blocker, Major, Minor and Info each have a direct
counterpart and Critical is the surplus level, sitting in the middle
rather than at the bottom as PMD's surplus does.

Decision pending as its own entry in docs/decisions.md. The intended
decision is that Critical maps to blocker (4), on the grounds that
SonarSource defines Blocker and Critical both in terms of bugs and
security flaws, while Major and Minor are both defined in terms of
developer productivity and Info as neither. The seam in SonarSource's
own vocabulary falls between Critical and Major, not between Blocker
and Critical.

This widens SonarQube's blocker band relative to PMD's, where only
priority 1 maps to blocker. The asymmetry is retained deliberately:
the study measures the tools as they behave rather than after forcing
them into parity.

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
once that section of the mapping is filled in. This section will need
revisiting again once the SonarQube column is filled.