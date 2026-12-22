# fr-7 compatibility baseline

[Evaluation guide](../README.md) · [Handoff protocol](PROTOCOL.md) · [Offline browser](index.html) · [Task index](index.csv) · [Catalog](tasks.jsonl) · [Configurations](requirements.csv) · [Semantic rules](heldout.jsonl) · [Suite](suite.json) · [Splits](units.csv) · [Release](manifest.json)

The 119 tasks span 111 scoring groups. The 172 goals expand into 456 target configurations. Each task also has one semantic slot, giving 575 required slots in total. The 119 semantic slots contain 122 preservation checks and two corrections. R-079, R-097 and R-098 share a scoring group. Cohort reports count it in both A and L, while the overall result counts it once.

The [target registry](targets.jsonl) records 223 historical records, 231 controlled receipts and two inline compatibility records. These describe how targets entered the suite. Every candidate requires fresh measurements. For cohort A, `reference` retains the historical contract identity. See `verified_tree` in the task catalog for the tree used in acceptance. Cohort L retains 200 target bindings, including 24 configurations with explicit profiles. The [execution registry](target_controls.jsonl) binds the environments and test inventories.

The [input masks](masks.jsonl) constrain the projection and editable regions for both protocols. [fr-8](../P5.145/) adds semantic checks to the same inputs.
