# Miragent Real-world 119

The release covers **119 tasks, 106 crates, 111 scoring groups and 172 goals**. Both protocols require the same 456 target configurations and one semantic slot per task. A task earns credit only when every required check passes. The method repair rate requires actual submissions and independent measurements.

| Entry point | Release | Preservation checks | Corrections | Semantic checks |
|---|---|---:|---:|---:|
| [dataset.py](dataset.py) or [dataset_fr8.py](dataset_fr8.py), default fr-8 | [P5.145](P5.145/) | 248 | 3 | 251 |
| [dataset_fr7.py](dataset_fr7.py), explicit fr-7 | [P5.139](P5.139/) | 122 | 2 | 124 |

[Install and run the evaluator](runner/README.md) to calibrate the [251 semantic checks](runner/semantic/) on the original packages or measure restored candidates. The public release includes all six target configurations for R-105. The remaining 450 require [measurements from an independent evaluator](runner/targets/) bound to the same request. A separate semantic report is available even when the full repair rate is unresolved.

## Verify the public release

Run these commands from the repository root with Python 3.9 or later. They use only the standard library, work offline and do not execute a model, Rust compiler, Miri or candidate code.

~~~sh
D=evaluation/realworld/dataset.py
E=evaluation/realworld/dataset_fr7.py
shasum -a 256 -c evaluation/realworld/SHA256SUMS
python3 -I -B "$D" summary
python3 -I -B "$D" verify --deep
python3 -I -B "$E" verify --deep
python3 -I -B "$D" check-split evaluation/realworld/folds.csv
~~~

- [SHA256SUMS](SHA256SUMS) lists paths relative to the repository root. It covers this directory and the two compatibility scripts. Obtain the list from a trusted commit.
- Both entry points check the two pinned catalogs, contracts, target bindings, split assignments and file inventories. Verification checks the digests and source trees of [111 original archives](../../Miragent-RealWorld/sources/), applies the frozen masks and [English projection](rw119/english.py), and compares all [2,901 input files](../../Miragent-RealWorld/inputs/). Counts in the result refer to the selected protocol.
- `--deep` also runs six offline regression suites covering invalid projections and splits, synthetic edits and handoffs across all 119 tasks in both versions, command-line output digests and 952 synthetic decisions. These tests do not measure method performance.
- `suite` outputs the complete contract. `summary` reports version and size. Both accept `--out` with a new absolute file path. Public verification sets `controlled` and `historical_verifiers` to false.

## Export method inputs

~~~sh
python3 -I -B "$D" export --out ../rw-example --id R-001
python3 -I -B "$D" export --out ../rw-all
~~~

Use a new directory outside the checkout whose parent already exists. Repeat `--id` to select multiple tasks or omit it for all 119. Both versions export identical masked Rust files. Keep the original archives and protected bytes with the evaluator. Review [sources and licenses](../../Miragent-RealWorld/NOTICES.md) before redistributing any material.

For blind evaluation, expose only the current task’s export to the method. Isolate the checkout, archives, other tasks, checks, retrieval caches, measurement environment, logs and candidate feedback. Record method and retrieval-corpus versions and any known prior exposure. Public code may overlap pretraining data. Split checks cannot rule this out.

## Validate splits

The [five optional folds](folds.csv) each contain 23 or 24 tasks. The official denominator is 119, with 90 tasks from cohort A and 29 from cohort L. The 111 scoring groups are distinct from the units used for splitting.

- Supply a CSV with exactly two columns, `a_id,split`, one row per task and a nonempty label. The `a_id` field contains an R-series task ID. The default `--policy crate` merges tasks sharing a scoring group, archive, original tree, visible input, verified result tree or crate name. Transitive closure yields 104 units.
- `--policy source` omits crate-name matching and yields 107 units. Both policies reject a unit split across sets. For training or tuning on a subset of tasks, prefer the stricter crate policy. Report held-out results separately from full-suite regression results.

## Prepare submissions and ingest measurements

The [fr-7 protocol](P5.139/PROTOCOL.md) defines histories, selection and evidence formats. The [fr-8 protocol](P5.145/PROTOCOL.md) adds mandatory checks and measurement fields. Select one protocol for a run and use the corresponding suite. Requests, trial IDs and measurements cannot be exchanged across versions.

The evaluator supplies all path variables as canonical absolute paths. `HISTORY` is the sealed history JSON. `REQUEST` and `REPORT` must be new files. `VAULT` points to the independent evaluator’s store. Obtain `TRUSTED_DIGEST`, the SHA-256 of its raw `manifest.json` bytes, through a separate trusted channel.

~~~sh
D=evaluation/realworld/dataset.py
python3 -I -B "$D" suite
python3 -I -B "$D" prepare --histories "$HISTORY" --out "$REQUEST"
python3 -I -B "$D" handoff --submissions "$HISTORY" --request "$REQUEST"
python3 -I -B "$D" score --histories "$HISTORY"
python3 -I -B "$D" score --histories "$HISTORY" --evaluator "$VAULT" --pin "$TRUSTED_DIGEST" --out "$REPORT"
~~~

`prepare` constructs the request. `handoff` restores edits in memory and checks digests. Neither executes a submission. The independent evaluator runs the checks and retains raw measurements. Omit both `--evaluator` and `--pin` to inspect delivery and unresolved tasks. A confirmed absence of a patch counts as failure. Missing tasks, missing measurements and infrastructure faults remain unresolved. In any affected scope, `rate` and `group_macro_rate` are `null`. The digest authenticates the supplied bytes only to the extent that the source of the digest is trusted.

The compatibility commands [score.py](../execution/repair/score.py) and [handoff.py](../execution/repair/handoff.py) also default to fr-8. For fr-7, pass `--release fr-7` or use [dataset_fr7.py](dataset_fr7.py). The Python modules retain the lower-level fr-7 parsers used by the inherited checks.

## Historical verification

The [pinned release files](rw119/pins.py) cover the current R-series catalogs. Compared with [the preceding release](https://github.com/jiuxiyan/Miragent-Dataset/tree/7263f400b5c5fc0feeae75f309666c53f2055cdd/evaluation/realworld), task IDs, derived bindings and both suite digests have changed. The English views preserve the line numbers and editable regions of the original projections. Use the current `suite` output to start a new evaluation.

The [fr-8 historical acceptance summary](P5.145/acceptance.json) records earlier controlled validation. It does not certify a new execution of the renumbered suites. This checkout includes semantic clients and environment setup scripts. Historical logs, reference repairs and the original environment are maintained separately. To inspect the original construction workflow or run the historical `verify --deep --controlled` checks, use the [construction archive](https://github.com/jiuxiyan/Miragent-Dataset/tree/58efa1aafea21570a6847677a7b57bb3607e54f1/evaluation/realworld) with the corresponding controlled materials. Neither controlled replay nor public verification establishes a method score.
