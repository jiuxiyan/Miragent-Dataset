# Miragent Dataset

**Miragent v2** contains 2,173 Rust repair tasks across two benchmarks. Each benchmark combines its original tasks with variants that keep the parent's repair objective and evaluation contract. A variant changes one visible Rust source file. Use the full task ID for submissions and the family ID for grouped reporting.

| Benchmark | Original tasks | Variants | Total | Scoring families | Data |
| --- | ---: | ---: | ---: | ---: | --- |
| [Miri](datasets/Miragent-Miri/) | 407 | 708 | **1,115** | 406 | [Index](datasets/Miragent-Miri/index.csv) · [Inputs](datasets/Miragent-Miri/inputs/) |
| [Real-world](datasets/Miragent-RealWorld/) | 119 | 939 | **1,058** | 111 | [Index](datasets/Miragent-RealWorld/index.csv) · [Inputs](datasets/Miragent-RealWorld/inputs/) |

[Data guide](datasets/) · [Construction methods](datasets/METHODS.md) · [Validation and limits](datasets/VALIDATION.md) · [Evaluation protocol](evaluation/combined/) · [Release manifest](datasets/manifest.json)

## Quick start

Run these commands from the repository root in a trusted checkout. The data, verification tools, export, submission preparation and offline scoring use Python 3.9+ and its standard library.

```sh
python3 -IB dataset.py summary
python3 -IB dataset.py verify

WORK=$(mktemp -d)
python3 -IB dataset.py export --dataset miri --id M-001-v01 --out "$WORK/miri"
python3 -IB dataset.py export --dataset realworld --id R-001-v01 --out "$WORK/realworld"
```

Omit `--id` to export a complete benchmark. The [Miri example](datasets/Miragent-Miri/inputs/M-001-v01/) has an editable entry file and a requirements document. The [Real-world example](datasets/Miragent-RealWorld/inputs/R-001-v01/) contains masked Rust source files. The evaluator restores the protected parts of the project.

**Only give the repair method the export for its current task.** Keep the checkout, other tasks, evaluation code, source archives, histories and receipts separate. Use the [published folds](datasets/#splitting) to keep related examples together.

## Evaluate a repair

Use [`dataset.py`](dataset.py) to prepare one immutable selection, measure it in an isolated environment and recompute the score from pinned evidence. [Submission layout and commands](evaluation/combined/) cover both benchmarks. Live measurement requires Apple Silicon macOS, Xcode Command Line Tools, Rustup and `sandbox-exec`. Cross-architecture Real-world cases also need Rosetta.

A repair must pass every target configuration under Miri and all required semantic checks. A passing run concerns the exercised paths. It cannot prove the absence of undefined behavior on other paths.

| Benchmark | Required target configurations | Targets runnable from the public checkout | Public semantic checks |
| --- | ---: | ---: | ---: |
| Miri | 1,260 | 1,260 | 12,765 executions, including repetitions |
| Real-world (fr-8) | 4,071 | 102 | 2,250 components |

Real-world uses external test clients for 3,969 configurations. The evaluator keeps those clients and reference repairs separate. Public execution can report semantic outcomes independently. **A missing required measurement leaves the task unresolved.** The scorer gives bounds and withholds the overall repair rate and family macro-average until every task has a decision. The [validation report](datasets/VALIDATION.md) distinguishes controlled checks from what can be reproduced with this checkout alone.

## Reproducibility and earlier versions

Pin the Git commit, release digest, task set, method version and runner receipts. Use `python3 -IB dataset.py verify --deep` for the full public verification and `python3 -IB evaluation/combined/test_release.py` for offline regression tests.

- `dataset.py` defaults to the combined suite. Add `--original-only` to `summary`, `export` or `prepare` to select just the parent population.
- The original [Miri data](Miragent-Miri/) and [evaluator](evaluation/miri/), [Real-world data](Miragent-RealWorld/) and [evaluator](evaluation/realworld/), and [original validation notes](evaluation/VALIDATION.md) remain available for exact protocol reproduction. The [parent release guide](https://github.com/jiuxiyan/Miragent-Dataset/blob/c66c50b734d74ba6a2aee55873878037c3f329d7/README.md) documents the 407 and 119 task versions, including fr-7 compatibility. Their commands accept the original IDs only.
- Original licenses and notices accompany the [Miri sources](Miragent-Miri/#source-and-licenses) and [Real-world packages](Miragent-RealWorld/NOTICES.md). Historical project material is on the [archived main branch](https://github.com/jiuxiyan/Miragent-Dataset/tree/codex/archive-main-before-miri-407) and [Miri development branch](https://github.com/jiuxiyan/Miragent-Dataset/tree/codex/miri-dataset-v1).
