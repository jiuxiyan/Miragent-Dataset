# Miragent Dataset

Two Rust repair benchmarks with separate inputs, evaluation protocols and scores. Real-world uses **fr-8** by default.

| Dataset | Task IDs | Scoring groups | Model inputs | Evaluation |
| --- | --- | ---: | --- | --- |
| [Miri](Miragent-Miri/) | `M-001` through `M-407` | 406 | [Rust entry points and task requirements](Miragent-Miri/inputs/) | [Runner](evaluation/miri/runner/) · [Submission format](evaluation/miri/) |
| [Real-world](Miragent-RealWorld/) | `R-001` through `R-119` | 111 | [Rust library files](Miragent-RealWorld/inputs/) | [Runner](evaluation/realworld/runner/) · [Submission format](evaluation/realworld/P5.145/PROTOCOL.md) |

Use the full ID, including the prefix and three digits, in paths, submissions and reports. The Real-world JSON field `a_id` takes an `R-` ID. Cohorts A and L describe provenance only. Pin the Git commit and suite for every experiment. An ID can refer to a different task in an earlier release.

## Test availability

A **target check** runs the candidate under Miri for a specified case and configuration. It checks for reported undefined behavior (UB), normal completion and any required postconditions. A pass covers only the paths exercised. **Semantic checks** test the behavior a repair must preserve or correct. A task earns repair credit only when every required target and semantic check passes.

| Dataset | Miri target checks available in this clone | Semantic checks available in this clone |
| --- | --- | --- |
| Miri | All 455 official configurations | All 407 tasks |
| Real-world (fr-8) | 6 of 456 configurations, all from the upstream tests for `R-105` | All 251 components across 119 tasks |

**Why are some Real-world tests kept separately?** The other 450 configurations across 118 tasks use external clients. Some reproduce known defects in real software. To limit misuse, the evaluator retains those clients separately. The [configuration list](evaluation/realworld/P5.145/requirements.csv) and [receipt requirements](evaluation/realworld/runner/targets/) are public. Each new submission needs its own measurements. Existing receipts support offline scoring of the same submission.

See [release validation](evaluation/VALIDATION.md) for the checks performed, expected results and input isolation tests.

## Quick start

Run the following commands from the repository root. Verification, export and offline scoring use the Python 3.9+ standard library. Live execution requires Apple Silicon macOS, Xcode Command Line Tools, Rustup and `sandbox-exec`. Cross-architecture Real-world cases also require Rosetta.

### 1. Verify and export the model inputs

```sh
python3 -IB evaluation/miri/dataset.py verify --deep
python3 -IB evaluation/realworld/dataset.py verify --deep

WORK=$(mktemp -d)
WORK=$(cd "$WORK" && pwd -P)
python3 -IB evaluation/miri/dataset.py export --out "$WORK/miri-inputs"
python3 -IB evaluation/realworld/dataset.py export --out "$WORK/realworld-inputs"
```

**Give the model only the exported files for its current task.** For one task, add `--id M-001` or `--id R-001` to the corresponding export command. Keep the checkout, Git history, source archives, other tasks, evaluator and run artifacts separate. Freeze candidate selection before testing. Report any tuning on public tests separately and document what the method could access.

### 2. Prepare the evaluation environment

```sh
M=evaluation/miri/runner
R=evaluation/realworld/runner
python3 -IB "$M/run.py" verify
python3 -IB "$R/run.py" verify
python3 -IB "$M/setup.py" --runtime "$WORK/miri-runtime"
python3 -IB "$R/setup.py" --runtime "$WORK/realworld-runtime"
```

Install only the runners you need. The first build downloads pinned toolchains and verifies dependencies. Use the [Miri single-task example](evaluation/miri/runner/README.md) or [Real-world calibration](evaluation/realworld/runner/README.md) to test the installation without a model or reference fixes. Use an isolated evaluation account or machine for candidate execution.

### 3. Measure sealed submissions

Set `M_HISTORY` and `R_HISTORY` to the absolute paths of the respective submission histories. Choose new output directories outside the checkout.

```sh
python3 -IB "$M/run.py" measure --runtime "$WORK/miri-runtime" \
  --histories "$M_HISTORY" --out "$WORK/miri-result" --jobs 2
python3 -IB "$R/run.py" measure --runtime "$WORK/realworld-runtime" \
  --histories "$R_HISTORY" --out "$WORK/realworld-result" --jobs 2
```

- **Miri** schedules 5,013 executions for a complete [407-task submission](Miragent-Miri/index.csv). `score.json` gives per-task outcomes, the repair rate and the macro-average over 406 groups.
- **Real-world** reports [semantic results](evaluation/realworld/runner/semantic/) in `semantics.json`. Add `--semantic-only` for that evaluation alone. To include external target results, add `--targets "$STORE" --targets-pin "$PIN"` with [receipts for the same request](evaluation/realworld/runner/targets/). If any tasks remain unresolved, the overall repair rate and group macro-average in `score.json` are `null`.

## Versions and archives

Record the runner and runtime digests alongside the Git commit and suite. The [fr-7 compatibility entry point](evaluation/realworld/dataset_fr7.py) retains the 124-component semantic protocol for the same Real-world inputs. Each protocol has its own suite, requests and receipts. Regenerate submissions and measurements for this release. Do not relabel earlier results.

Historical project material is available on the [archived main branch](https://github.com/jiuxiyan/Miragent-Dataset/tree/codex/archive-main-before-miri-407) and the [Miri development branch](https://github.com/jiuxiyan/Miragent-Dataset/tree/codex/miri-dataset-v1).
