# fr-8 default protocol

[Evaluation guide](../README.md) · [Handoff protocol](PROTOCOL.md) · [Offline browser](index.html) · [Task index](index.csv) · [Goal coverage](coverage.csv) · [Catalog](tasks.jsonl) · [Configurations](requirements.csv) · [Semantic rules](heldout.jsonl) · [Suite](suite.json) · [Splits](units.csv) · [Release](manifest.json)

fr-8 retains all 119 [fr-7](../P5.139/) tasks, 111 scoring groups, input files and 456 target configurations. Each semantic slot keeps its original criteria under `inherited`. The `supplements` lists add 127 required checks, bringing the total to **248 preservation checks and three corrections**.

Each task still has one semantic slot. There are 108 tasks with two checks each, nine with three, and two with four (R-061 and R-096). Corrections apply to R-061, R-096 and R-097.

The [historical acceptance summary](acceptance.json) covers the 124 inherited and 127 additional checks from the original controlled release. It reports no method trials or independent human review. See [historical verification](../README.md#historical-verification) for the scope of that record.

Passing a check establishes only the listed behavior. Evidence for another removal order in R-001, full decoding in R-032 and another compact input in R-091 came from the reference version alone. The current R-032 check covers the instruction object. Retrying the failed region directly in R-003 and combining edits in R-114 remain disputed.
