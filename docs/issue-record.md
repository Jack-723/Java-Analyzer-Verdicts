# Normalised issue record

One record per finding, emitted by every parser, flat schema. Severity
is stored as the tool reported it and never translated at parse time
(D-003); mapping to the common scale happens downstream from
config/severity-mapping.yaml.

| field | type | source |
|---|---|---|
| `task_id` | string | harness; identifies the ScenEval task |
| `model` | string | harness; pinned model identifier |
| `tool` | string | one of `pmd`, `checkstyle`, `spotbugs`, `sonarqube` |
| `file` | string | class file name as the analyser reported it |
| `rule` | string | native rule identifier, unmodified |
| `native_severity` | int or string | see below |
| `confidence` | int or null | SpotBugs only |
| `line` | int or null | may be absent |
| `message` | string | as reported |

`native_severity` differs in type by tool and is stored as emitted:
PMD `priority`, an integer 1 to 5 where 1 is most severe; Checkstyle
`severity`, one of `info`, `warning`, `error`; SpotBugs `rank`, an
integer 1 to 20 where 1 is most severe; SonarQube `severity`, one of
`INFO`, `MINOR`, `MAJOR`, `CRITICAL`, `BLOCKER` in upper case. Each
has an entry in config/severity-mapping.yaml.

`confidence` carries SpotBugs' `priority` attribute, an integer 1 to 3
where 1 is highest confidence. This is not a severity. It is stored
separately so the confidence threshold can be raised downstream rather
than by re-running the corpus (D-006). It is null for the other three
analysers.

`line` is null where the analyser reports a finding against a file
rather than a line. Observed in SonarQube output on 16 December 2026.

`task_id` and `model` are written by the harness rather than parsed out
of the file path, because 2,000 generated classes will share class
names across tasks and models and the path layout may change.

SonarQube records cover open issues only. The API returns closed issues
from previous scans of the same project; the parser keeps records whose
`issueStatus` is `OPEN`. The raw JSON is stored unfiltered so the
cleanup is auditable.