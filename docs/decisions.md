# Decisions 

**D-001** SonarQube Standard Experience rather than MQR mode. New SonarQube instances are assigned to MQR by default, which allocate a seperate severity per software quality, so one issue can have multiple severities at once. Standard gives only one type and severity per issue. The other 3 analyzers (PMD, Checkstyle and SpotBugs) all give only one severity per finding, so choosing the Standard Experience made more sense and keeps the analyzers consistent.

**D-002** four-level common severity scale. Blocker 4, major 3, minor 2, info 1. The ceiling is set by Checkstyle, which only has three usable levels, so a finer scale would be invented precision. Thresholds: baseline floor 3, strict 2, loose 4.

**D-003** parsers emit raw issue records, mapping applied downstream. Each parser outputs file, tool, rule id, native severity, line, message, with no severity translation. Mapping is applied later from config/severity-mapping.yaml. This is what makes the stricter and looser sensitivity runs cheap, because they re-read stored issues rather than re-running the analysers. 

**D-004** explicit compile gate. SpotBugs needs bytecode, PMD and Checkstyle read source, SonarQube wants a project. A class that doesn't compile yields three verdicts and a silent SpotBugs absence, which would inflate measured disagreement. Compile outcome is recorded per task-model pair and non-compiling classes are handled explicitly rather than dropped. Each class also needs its own directory and package, both to avoid name collisions and to compile cleanly.

**D-005** duplication rules excluded from SonarQube. Four models generating solutions to the same task produce near-identical code by design. SonarQube would flag that as duplication, the other three tools do no cross-file analysis, so including it would create disagreement that is an artefact of my experimental design rather than a property of the tools.