# Release validation

These checks exercise the tools on Apple Silicon macOS. They do not measure a model. The repository excludes reference repairs, submitted histories and raw execution logs.

## Verify a fresh clone

Run these commands from the repository root with Python 3.9 or later. They work offline. For live measurements, first [prepare the evaluation environment](../README.md#2-prepare-the-evaluation-environment).

```sh
python3 -IB evaluation/miri/dataset.py verify --deep
python3 -IB evaluation/miri/runner/run.py verify
python3 -IB evaluation/realworld/dataset.py verify --deep
python3 -IB evaluation/realworld/runner/run.py verify

W=$(mktemp -d)
W=$(cd "$W" && pwd -P)
python3 -IB evaluation/miri/dataset.py export --out "$W/miri"
python3 -IB evaluation/realworld/dataset.py export --out "$W/realworld"
diff -qr Miragent-Miri/inputs "$W/miri"
diff -qr Miragent-RealWorld/inputs "$W/realworld"
```

Both comparisons should exit with status 0 and no differences. The Miri export contains 837 files and the Real-world export contains 2,901 files. Send only the current task's exported directory to the method. Retain the runner version, environment digest, sealed submissions and receipts for offline scoring.

## Numbering and English inputs

The Miri identifiers run from `M-001` to `M-407`, and Real-world identifiers run from `R-001` to `R-119`. This release preserves task membership, scoring groups, target configurations, semantic checks and Real-world fold assignments. Use the current suite IDs for new submissions.

- **Miri** retains the upstream files, Rust entry points and support files byte for byte. Each task has English requirements. The public semantic tests and observation rules stay on the evaluator side.
- **Real-world** retains the original 111 package archives as immutable inputs to reconstruction. The English model views change 25 Rust files in `R-028` and `R-037`. Source line numbers, line endings and editable ranges stay fixed. English comments explain 30 original messages and labels. Rust Unicode escapes preserve their values and the character data used by the tests. The evaluator validates the English views against the original masked files and restores unchanged upstream code when applying edits.

## Miri 407

All 407 reference repairs passed across 406 scoring groups, with no unresolved tasks. The runner checked the configuration bindings before executing the following 5,013 checks.

| Check | Executions |
| --- | ---: |
| Official target configurations | 455 |
| Inherited tests | 581 |
| Behavior preservation tests | 1,737 |
| Entry observations | 455 |
| Independent behavior observations | 1,785 |

Seven additional control submissions exercised 133 checks. Two alternative implementations passed. Two changes in behavior produced `behavior_changed`, two missing entry operations produced `entry_violation`, and the unchanged input produced `target_rejected`. The [single-task example](miri/runner/README.md) reproduces the last case without a reference repair.

## Real-world 119 · fr-8

[Calibration on the original packages](realworld/runner/README.md) covers 251 semantic components. Expect 248 preservation checks to pass. The correction checks should report `behavior_changed` for `R-061` and `wrong_result` for `R-096` and `R-097`. In `calibration.json`, `unexpected` should be empty.

We also submitted one whitespace edit per task, preserving line endings. All 248 preservation checks passed and the three correction checks returned the expected failures above. This left 116 tasks with passing semantics, three with failing semantics and none unresolved.

The same run measured all six upstream target configurations for `R-105`. The whitespace edit left the original behavior intact, so the task received `failed_target`. The [target protocol](realworld/runner/targets/) requires separate measurements for the other 450 configurations. Without those measurements, 118 tasks remain unresolved for the combined score and both aggregate repair rates are `null`.

The earlier release also compared local execution and imported receipts for the six upstream target configurations of `R-105`. Receipts are bound to one suite, request and submission. Use fresh measurements when evaluating a different submission.
