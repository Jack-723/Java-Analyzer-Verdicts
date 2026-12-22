# Decisions 

**D-001** SonarQube Standard Experience rather than MQR mode. New SonarQube instances are assigned to MQR by default, which allocate a seperate severity per software quality, so one issue can have multiple severities at once. Standard gives only one type and severity per issue. The other 3 analyzers (PMD, Checkstyle and SpotBugs) all give only one severity per finding, so choosing the Standard Experience made more sense and keeps the analyzers consistent.

**D-002** four-level common severity scale. Blocker 4, major 3, minor 2, info 1. The ceiling is set by Checkstyle, which only has three usable levels, so a finer scale would be invented precision. Thresholds: baseline floor 3, strict 2, loose 4.

**D-003** parsers emit raw issue records, mapping applied downstream. Each parser outputs file, tool, rule id, native severity, line, message, with no severity translation. Mapping is applied later from config/severity-mapping.yaml. This is what makes the stricter and looser sensitivity runs cheap, because they re-read stored issues rather than re-running the analysers. 

**D-004** explicit compile gate. SpotBugs needs bytecode, PMD and Checkstyle read source, SonarQube wants a project. A class that doesn't compile yields three verdicts and a silent SpotBugs absence, which would inflate measured disagreement. Compile outcome is recorded per task-model pair and non-compiling classes are handled explicitly rather than dropped. Each class also needs its own directory and package, both to avoid name collisions and to compile cleanly.

Amended 22 December 2026: the per-class package requirement is dropped. D-017 commits the harness to writing the model's code unaltered, and inserting a package declaration would be an alteration. One directory per model is sufficient, since the only name collision is the four models each producing Task<NNNN> for the same task, and javac compiles a file with no package declaration without complaint. D-008 already disables package rules in all four analysers, so nothing downstream depends on the declaration either.

**D-005** duplication rules excluded from SonarQube. Four models generating solutions to the same task produce near-identical code by design. SonarQube would flag that as duplication, the other three tools do no cross-file analysis, so including it would create disagreement that is an artefact of my experimental design rather than a property of the tools.

**D-006** SpotBugs runs at the lowest confidence threshold. SpotBugs filters its own output by confidence before reporting. Its priority attribute records confidence, where 1 is high and 3 is low, and the reporting threshold keeps findings at or above the chosen level. Verified on a test class: the default threshold reported two findings, -low reported three, and -high reported none, although the class contained four deliberate defects. The harness runs SpotBugs with -low and stores priority on each raw issue record, so that the confidence threshold is applied downstream from configuration in the same way as the severity floor under D-003. Collecting at the default would discard low-confidence findings irrecoverably and force a full re-run of the corpus to recover them.

**D-007** PMD runs the quickstart.xml ruleset. PMD ships no default ruleset and requires one to be named explicitly, so the choice of ruleset is unavoidable rather than a departure from a default. quickstart.xml is PMD's own curated subset, maintained by the project and recommended as a starting configuration, which makes it the least arbitrary option available and the one a reader is most likely to be able to reproduce. The alternative of enabling PMD's full rule set would include rules the project itself considers noisy or situational, and would widen measured disagreement for reasons attributable to configuration rather than to the tools. The ruleset is recorded in config/analyzers.yaml and pinned alongside the PMD version, since rule contents change between releases.

**D-008** Package declaration rules are disabled in all analysers. Model-generated classes are written to disk by the harness without a package declaration, and each class is compiled to its own output directory to prevent name collisions (D-004). Analysers that check for package structure therefore fire on every class in the corpus. PMD's NoPackage was observed at priority 3, mapping to minor under D-002. Checkstyle fires a different rule depending on the configuration: google_checks reports a missing package declaration via PackageDeclarationCheck, while sun_checks reports a missing package-info.java file via JavadocPackageCheck. Under the strict threshold, which fails on minor and above, these findings would fail all 2,000 classes on every analyser for a reason originating in the harness's file layout rather than in the generated code, removing the strict variant's ability to discriminate between models or tools. The finding carries no information about the code under study, so the responsible rules are disabled in each analyser's configuration rather than suppressed by adding package declarations to the generated classes, which would require modifying the experimental material itself.

PMD is run against rulesets/pmd-capstone.xml, which inherits quickstart.xml and excludes NoPackage; this was verified against a test class, where the excluded rule disappeared and the remaining four findings were unaffected. Checkstyle provides no mechanism for excluding a rule from a referenced configuration, so the chosen stock configuration will be copied into rulesets/ with the relevant module removed. That copy is deferred until the Checkstyle configuration is chosen, and has the secondary benefit of placing the exact rule set used inside the repository rather than relying on the configuration bundled with the installed Checkstyle version. The SonarQube equivalent is not yet identified and is deferred to the SonarQube run scheduled for 15 December 2026.

**D-009** Checkstyle runs the Google configuration. Checkstyle ships no default rule set, so a configuration must be chosen. On a test class with four deliberate defects, google_checks reported twelve findings including the empty catch block; sun_checks reported seven and missed it. A purpose-written configuration was rejected because selecting the rules that generate the study's own disagreement measure would make the result a function of that selection. google_checks is used because it is a third-party published configuration and detected a defect the alternative missed. It is copied to rulesets/checkstyle-capstone.xml so the exact rule set is recorded here and does not change with the installed Checkstyle version; the copy differs from the original only in the removal of PackageDeclarationCheck under D-008.

Two consequences are accepted rather than corrected. Every finding under this configuration carries the severity warning, so Checkstyle cannot discriminate by severity. Warning maps to minor (2) under D-002, following Checkstyle's own ordering of its native levels, ignore, info, warning and error, which is a translation of the tool's vocabulary rather than a judgement about which checks matter. Checkstyle can therefore fail a class only under the strict threshold of 2; at baseline and loose it passes every class, including classes it has flagged. This is reported as a result rather than remedied by reassigning severities, which would reintroduce the selection problem above. Checkstyle's output is also dominated by formatting: on the test class, seven of eleven findings were indentation violations arising from a two-space versus four-space difference rather than from any deliberate defect. If generated code is uniformly four-space indented, these findings will fire on every class and Checkstyle's verdict will be constant. The rules are retained, and because D-003 stores each finding with its rule identifier, disagreement can be reported with and without formatting rules as a downstream sensitivity analysis. The pilot run will establish whether the effect is in fact uniform across the corpus.

**D-010** SpotBugs runs at the default effort level. SpotBugs offers three effort levels, min, default and max, which control the depth of analysis performed and therefore which detectors run. The default level is used, on the same reasoning as D-009: it is the level distributed by the project and was not selected by reference to its effect on the results. This differs from the treatment of the confidence threshold in D-006, where the lowest setting was chosen deliberately, because confidence is recorded on each finding and a low-confidence run can be filtered upward afterwards, whereas effort determines which analyses are performed at all and findings not produced cannot be recovered without re-running the corpus. Runtime at both default and max will be measured during the pilot run on 22 December, while the harness remains unfrozen, and the decision revisited if the cost of max proves negligible.

**D-011** SonarQube runs the Sonar way core quality profile. SonarQube separates its rule catalogue from the quality profile that determines which rules are active for a language, so a rule can exist in the catalogue and never fire. The Java profile on the instance is Sonar way core, marked Built-in and Default, and it was exported on 14 December 2026 to rulesets/sonar-way-core-2026-12-14.xml so that the exact rule set is recorded in the repository and does not change with the server version. The profile activates 263 of the 780 Java rules available. It is kept for the same reason given in D-007 and D-009: it is the configuration published by the vendor, and choosing a different profile after observing which results it produces would make the study's disagreement measure a function of that choice. Two consequences are accepted rather than corrected. SonarQube's coverage on this corpus is narrower than PMD's, and verifiably so: of the rules predicted against the fixture set, S1166 for exception handling, S1068 for unused private fields, S2259 for null dereference and S1481 for unused local variables are all inactive, which made four fixture predictions unachievable; these are recorded as misses in fixtures/expected.md rather than amended, since amending predictions after the run would remove their purpose. No Info-severity rule is active in the profile either, so the Info level of D-002 is unreachable for SonarQube in practice.

**D-012** SonarQube Critical maps to blocker. Standard Experience (D-001) assigns one severity per issue drawn from five levels, Blocker, Critical, Major, Minor and Info, while the common scale of D-002 has four. Critical is the surplus level and sits in the middle, so one seam has to be collapsed. Critical is mapped to blocker (4) rather than to major (3) because SonarSource's own definitions break at that point: Blocker and Critical are both defined in terms of bugs and security flaws, whereas Major and Minor are defined in terms of developer productivity. The mapping is recorded in config/severity-mapping.yaml alongside the other three analysers. The consequence is that any Critical finding fails a class at all three thresholds, including the loose variant that is intended to be permissive. The fixture set contains this case directly: NanEquality.java is reported by SonarQube as java:S9147, Bug, Critical, and by PMD as ComparisonWithNaN at priority 3, which maps to minor. The two analysers therefore return opposite verdicts at the baseline threshold on the same defect on the same line, and that disagreement originates entirely in the severity mapping rather than in detection. This is the mapping decision most exposed to challenge and is stated here so that the sensitivity of the result to it can be tested downstream under D-003.

**D-013** SonarQube project state, result retrieval and scan completion. SonarQube differs structurally from the other three analysers: PMD, Checkstyle and SpotBugs are stateless command-line tools that read files and write a report, whereas SonarQube is a server with a database that treats each scan submitted under a project key as the next version of the same project. Three rules follow, each verified against output rather than inferred from documentation. First, a single project key is reused for the whole corpus and the scanner is pointed at one class per scan, rather than creating 2,000 projects or deleting the project between scans. This is safe because SonarQube closes issues belonging to files that are absent from the current scan: verified on 16 December 2026 by scanning only EqualsNull.java while NanEquality.java remained untouched on disk, after which the issue on NanEquality.java was returned with status CLOSED and resolution FIXED. Second, the parser keeps only issues whose issueStatus is OPEN. The api/issues/search endpoint returns closed issues from earlier scans unless filtered, and an unfiltered read was the reason a finding from a deleted file initially appeared in the 16 December results. The raw JSON is stored unfiltered under fixtures/runs/ so that the cleanup is auditable rather than assumed. Third, the harness polls api/ce/task until the task status is SUCCESS before fetching issues. The scanner process exiting means only that the analysis report was uploaded, not that the server has processed it, so an immediate read returns the state from the previous scan. This failure is silent and would otherwise return a plausible but wrong verdict for every class in the corpus. A single-file scan completed in 2.8 seconds on the study machine, which puts the SonarQube portion of a 2,000-class run at roughly two hours.

**D-014** Findings are counted as emitted and are not deduplicated. A single defect can produce more than one finding from the same analyser. Observed in fixtures/runs/2026-12-16/spotbugs.xml, where the one deliberate defect in BrokenNullCheck.java produces both NP_ALWAYS_NULL, in CORRECTNESS at rank 5, and NP_LOAD_OF_KNOWN_NULL_VALUE, in STYLE at rank 19, while PMD reports the same defect once as BrokenNullCheck at priority 2. No deduplication is applied. The decision cannot affect the study's measure, because a verdict is determined by the worst finding on a class and a duplicate cannot change a maximum. Deduplicating would instead require asserting that two findings constitute one defect, which no analyser reports and which the messages here contradict, since one describes the load of a known null value and the other the dereference of a value that is always null. The consequence accepted is that raw finding counts are not comparable between analysers, because they partly reflect how finely each tool divides its detectors rather than how much each tool found. Finding counts are therefore reported descriptively and are never used as a result.

**D-015** The prompt is ScenEval's problem statement plus its signature constraint
Each model receives the contents of the task's `task.txt`, which is the
problem statement, together with the contents of its
`methodSignatures.txt`, which constrains the interface. The second file
reads as a prompt already. For task
`06fbfa2d-561e-4aad-91cf-877ca0289352` it says "Only use the method
signatures public String mAndTstring(String, String), public static void
main(String[]) to generate code for the Problem Description: ...". The
paraphrases that make up most of the corpus are not used.

A task in this study is an original ScenEval problem, identified by its
UUID, not by the `Test<N>` directory that contains it. A `Test<N>`
directory holds one original and a set of paraphrases of it, which were
the subject of the original paper and are irrelevant here. The original
is identifiable by the presence of `NumberOfParaphrases.txt` in its
directory; a paraphrase carries `distanceFromOriginalTask.txt` instead.
Verified on 19 December 2026 against `Raw Data/Codex/BLEU`, which holds
900 `Test<N>` directories containing 9,273 UUID directories between them,
of which 782 are originals and 8,356 are paraphrases.

The alternative considered was sending the problem statement alone and
letting each model decide what to build. It was rejected because code
volume would then vary by model for reasons unrelated to code quality. A
model that answers a task with three helper methods has written more
lines for an analyser to object to than one that answers it with a single
method. The first research question is unaffected, since disagreement is
measured within one class, but the second one is not: a model ranking
built on uncontrolled code volume is partly a ranking of verbosity.

The deciding argument is the one already made in D-007, D-009 and D-011.
`methodSignatures.txt` is part of ScenEval as published, so using it is
using the benchmark as its authors released it. Composing an original
prompt instead would introduce a researcher degree of freedom at the one
point that shapes the entire corpus.

Cost accepted: developers do not normally hand a model a mandated method
signature, so these results describe constrained generation rather than
free-form generation. This is stated as a limitation rather than
corrected.

Second cost, a property of the dataset. Of the 9,273 UUID directories in
`Raw Data/Codex/BLEU`, 9,270 contain `task.txt` but only 7,945 contain
`methodSignatures.txt`. Extraction on 19 December 2026 produced 556
usable tasks from the 782 originals, with 34 directories unreadable at
the filesystem level and the remainder missing one of the two files. The
usable pool is therefore smaller than the published corpus and the
difference is reported. Extending the scan to `Raw Data/Codex/ChrF` added
no new tasks, confirming that the ten metric directories hold the same
set of original problems and differ only in their paraphrases. 556
exceeds the 500 the design requires.

The extracted prompts are stored in `data/sceneval-tasks.jsonl`, one JSON
object per line, carrying the UUID, the problem statement, the signature
constraint and the source path. The harness reads that file and never
touches the corpus again, so the corpus is an input to extraction rather
than a dependency of the pipeline.

Amended 21 December 2026, after reading the extracted file rather than a
single example. The prompt is `methodSignatures.txt` alone, not that
file together with `task.txt`. Every one of the 556 extracted signature
strings contains the full problem description and the language line
verbatim, and none contains the Problem Id line, so sending both files
would repeat the problem statement twice in every prompt while adding
only the UUID, which the harness already stores as a field. The
substance of this decision is unchanged: the prompt is ScenEval's own
text, carrying its own signature constraint, rather than a prompt
composed for this study.

Two properties of that text are recorded here. First, the corpus stores
line breaks as the two literal characters backslash and n rather than as
newlines. The harness converts them to real newlines when building the
prompt, which changes presentation and no wording; the stored data file
in `data/sceneval-tasks.jsonl` is left exactly as the corpus has it, so
the departure lives in one line of harness code and remains visible.
Second, the prompts are not uniform: 145 of the 556 end with "Avoid
using Solution as the class name" and the remaining 411 do not. This is
a property of ScenEval as published and is left in place. It cannot
affect either research question, because all four models receive the
identical prompt for a given task, so the instruction is constant within
a task and varies only between tasks. Where it appears it is compatible
with D-016, which mandates `Task<NNNN>` and therefore already excludes
the name the corpus warns against.

**D-016** Generated classes carry a fixed synthetic name
Every generated class is named `Task<NNNN>`, zero-padded to four digits
and keyed to the task's position in the frozen task list, and is written
to `Task<NNNN>.java`. The name is given to all four models as part of the
prompt, so the four classes generated for one task share it.

This is necessary because D-015 does not settle it. `methodSignatures.txt`
constrains the method signatures but says nothing about the class, and
Java requires a public class to match its file name, so something has to
supply it.

Two alternatives were rejected. The first was to let each model choose
and parse the name out of the response, which makes every file path
depend on parsing LLM output correctly 2,000 times and reintroduces the
confound D-015 exists to remove: if one model habitually writes
`Solution` and another writes `StringManipulationHelperUtil`, part of the
resulting Checkstyle ranking measures that habit. The second was to take
the name from ScenEval's own reference solution, rejected on coverage, as
only 603 of the 900 `Test<N>` directories in `Raw Data/Codex/BLEU`
contain `GivenSolution.java`.

Cost accepted: class naming is not measured for any model in this study.
The cost is small and was checked rather than assumed.
`rulesets/checkstyle-capstone.xml` declares sixteen naming modules:
`TypeName` twice, `GoogleMethodName`, `GoogleNonConstantFieldName`,
`LocalVariableName`, `LocalFinalVariableName`, `ParameterName`,
`CatchParameterName`, `LambdaParameterName`, `PatternVariableName`,
`RecordComponentName`, `PackageName`, `ClassTypeParameterName`,
`InterfaceTypeParameterName`, `MethodTypeParameterName`,
`RecordTypeParameterName` and `AbbreviationAsWordInName`. Only the first
`TypeName` instance governs class names, scoped to `CLASS_DEF` at line
236. The rest fire on methods, fields, locals, parameters, type
parameters and packages, all of which the model still chooses freely.
`AbbreviationAsWordInName` at line 327 includes `CLASS_DEF` among its
tokens and is therefore partly clipped as well.

`Task0001` satisfies both. The `TypeName` instance at line 236 sets
`format` to `^[A-Z][a-zA-Z0-9]*(?:[0-9](?:_[0-9]+)*)?$`, which it
matches, and `AbbreviationAsWordInName` is configured with
`allowedAbbreviationLength` of 0, which objects to runs of capitals and
finds none. Confirmed empirically on 22 December 2026.
`fixtures/src/Clean.java`, which produces no Checkstyle findings, was
copied with its class renamed to `Task0001` and run against
`rulesets/checkstyle-capstone.xml`. The output contained no findings, so
neither `TypeName` nor `AbbreviationAsWordInName` objects to the
synthetic name.

Because the name is identical across all four models, it cannot bias the
comparison between them. It removes the extraction of a class name from
model output as a failure mode, though the related problem of a response
containing several top-level classes or no public class remains and is
settled separately.

**D-017** Java is extracted from a model response by a fixed mechanical
rule. The harness applies one rule to all four models and runs it
without human inspection. A response is searched for fenced code blocks
opened with three backticks and the tag `java`. If exactly one is
present, its contents are the candidate. If several are present, the
candidate is the block containing the string `public class Task<NNNN>`
for the task's assigned name; if no block contains it, or more than one
does, the response is recorded as an extraction failure. If no
`java`-tagged block is present, the whole response is the candidate only
when its first non-blank line begins with `package`, `import`, `public
class` or `class`; otherwise it is an extraction failure.

The candidate is written to `Task<NNNN>.java` unaltered. The harness
does not strip prose, repair syntax, add imports, or rename the class.
Code that does not compile is caught by the compile gate rather than
corrected, and a response whose public class is not named `Task<NNNN>`
is recorded as a failure rather than renamed to match. The reason for a
mechanical rule is that any cleanup the harness performs is a researcher
intervention applied unevenly across models, since models fail in
different ways, and a harness that repairs output measures the repairs
as much as the code. Refusing to rename follows the same logic: D-016
supplies the class name in the prompt, so a mismatch is a failure to
follow the prompt, and silently correcting it would hide a real
difference between models.

Retries are limited to transport failures, meaning a network error or a
5xx response from the provider, which are retried once. An extraction
failure or a compile failure is never retried, because retrying until a
model succeeds would measure the number of attempts allowed rather than
the model.

Cost accepted: some responses that a human would judge to contain usable
code are discarded, and the discard rate will differ by model. This is
reported rather than corrected. The harness records, per model, the
count of transport failures, extraction failures, class-name mismatches
and compile failures, and these counts are published alongside the
verdict results. A task on which any of the four models fails is dropped
for all four, so that every analysed task carries a complete set of four
classes and the model comparison stays balanced. The consequence is that
the usable task count is set by the worst-performing model, and the
number of tasks generated must therefore exceed the number required.
How far it must exceed it is measured by the pilot rather than assumed
here.

**D-018** Model identifiers and generation settings. The four models are
`gpt-6-astra` and `gpt-6-luna` from OpenAI and `claude-opus-5-5` and
`claude-haiku-5-5` from Anthropic, recorded in config/models.yaml and
verified against each provider's /v1/models endpoint on 21 December
2026. The pairing holds generation constant within each provider, one
flagship and one efficient model from the same release family, so that
the comparison within a provider isolates capability tier rather than
mixing it with release date. Generation settings are temperature 0, one
sample per task and a maximum of 2048 output tokens, applied identically
to all four. Temperature 0 is used for reproducibility and is not a
guarantee of identical output across calls, which is stated rather than
assumed. The cost accepted is that none of the four identifiers is a
dated snapshot. Both providers publish dated variants for older models,
`claude-haiku-4-5-20251001` and `gpt-5.4-2026-03-05` among them, but no
dated variant is offered for any of the four selected, so each is an
alias the provider can repoint during the study. The mitigation is that
the harness records the model field returned in every API response
alongside the generated code, so the serving version is captured per
call and a change can be detected in the data rather than passing
unnoticed.

Amended 21 December 2026, after the setting was tested rather than
assumed. Temperature 0 is not available on any of the four models and
the clause above requiring it is withdrawn. Anthropic returns
`temperature is deprecated for this model` for both `claude-opus-5-5`
and `claude-haiku-5-5`, and OpenAI returns `temperature does not support
0 with this model, only the default (1) value is supported` for both
`gpt-6-astra` and `gpt-6-luna`. The request is rejected outright rather
than silently ignored, so the setting cannot be applied by any of the
four. Generation therefore runs at each provider's default sampling and
the harness sends no temperature parameter at all.

The remaining settings are unchanged and are applied identically to all
four: one sample per task, a maximum of 2048 output tokens, and the same
prompt text for a given task. What can no longer be claimed is that the
four are held at the same sampling temperature, because neither provider
discloses the default its models run at and the two defaults need not
match. The parameter is simply absent from every request, which is the
only form of uniformity available.

The cost accepted is that generation is not reproducible. Re-running the
harness on the same tasks will not return the same 2,000 classes, and
one sample per task is a draw from the model's output distribution
rather than a single settled answer. This does not affect either
research question, both of which compare analysers over a corpus that is
fixed once generated rather than requiring the corpus to be regenerable.
The mitigation is that the corpus is archived rather than reconstructed:
the harness writes every raw API response, with the model identifier the
provider returned and the token usage, to
`generated/<model>/responses.jsonl`, and that file is committed alongside
the generated `.java` files. The exact code on which every verdict was
produced is therefore recoverable from the repository even though it
cannot be generated again.