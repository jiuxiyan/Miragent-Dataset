# Miragent Real-world Dataset

**119 tasks · 111 scoring groups · 106 crates · 172 goals · 456 target configurations**

The original cohort (A) contributes 90 tasks and the legacy cohort (L) contributes 29. Both scoring protocols use the same model inputs. The `a_id` field holds the task ID, from `R-001` to `R-119`.

[Browse inputs](inputs/) · [Task catalog](../evaluation/realworld/P5.145/tasks.jsonl) · [Evaluation guide](../evaluation/realworld/README.md) · [Crates and licenses](NOTICES.md) · [Archive digests](notices.jsonl)

## Export a task

Give the repair method only the Rust files for the current task. Preserve the directory structure. For example, copy [R-001](inputs/R-001/) or run this command from the repository root to export it to a new directory outside the checkout.

~~~sh
python3 -I -B evaluation/realworld/dataset.py export --out ../rw-example --id R-001
~~~

Omit `--id R-001` to export all 119 tasks. The inputs contain 2,901 selected Rust files. Spaces mask portions of comments, documentation and tests. Preserve paths, masking, whitespace and line endings. The evaluator restores protected bytes and applies allowed edits to the original project. The input directory alone is incomplete as a Cargo project.

Of these files, 2,876 match the original masked bytes. The [English projection](../evaluation/realworld/rw119/english.py) binds the original and English digests for 25 files in R-028 and R-037. Comments and local variable names appear in English. Where the program expects a specific message or label, an English comment explains its meaning and Rust Unicode escapes preserve its original value. The masked regions, line counts and editable lines are unchanged. Byte offsets can change. When editing `pool.rs` in R-028, keep the six linked lines that use the English local names consistent.

Keep the [original packages](sources/), catalogs, evaluation code and historical material separate from the repair method.

## Choose a scoring protocol

| Entry point | Protocol | Required semantic checks |
|---|---|---:|
| [dataset.py](../evaluation/realworld/dataset.py) | **fr-8 by default**, with 248 preservation checks and 3 corrections | 251 |
| [dataset_fr7.py](../evaluation/realworld/dataset_fr7.py) | fr-7 compatibility baseline | 124 |

Both versions share the same targets and inputs but use distinct contracts. Record the scoring version with every experiment. The [semantic clients](../evaluation/realworld/runner/semantic/) and [runner](../evaluation/realworld/runner/) belong on the evaluator side.

**Every task requires both target and semantic checks.** Miri checks the specified execution paths for undefined behavior and expected results. Semantic checks cover functional behavior. A checkout includes all 251 fr-8 semantic checks and the six target configurations for R-105 that ship with its crate. The other 450 configurations require separately held test clients. See the [release scope](../README.md#test-availability) and [instructions for obtaining measurements](../evaluation/realworld/runner/targets/) for the same candidate request.

## Provenance and integrity

The [release before renumbering](https://github.com/jiuxiyan/Miragent-Dataset/tree/7263f400b5c5fc0feeae75f309666c53f2055cdd) contains the [P5.139 catalog](https://github.com/jiuxiyan/Miragent-Dataset/blob/7263f400b5c5fc0feeae75f309666c53f2055cdd/evaluation/realworld/P5.139/tasks.jsonl) and [P5.145 catalog](https://github.com/jiuxiyan/Miragent-Dataset/blob/7263f400b5c5fc0feeae75f309666c53f2055cdd/evaluation/realworld/P5.145/tasks.jsonl). Both historical exports agreed on every path and byte. The [earlier construction archive](https://github.com/jiuxiyan/Miragent-Dataset/tree/58efa1aafea21570a6847677a7b57bb3607e54f1) is also available on `codex/archive-main-before-miri-407`.

Deduplication by filename and SHA-256 leaves 111 original `.crate` files for the 119 tasks. For example, [R-079](inputs/R-079/), [R-097](inputs/R-097/) and [R-098](inputs/R-098/) share an archive and scoring group but retain separate task directories and IDs.

The [notices](NOTICES.md) list authors, license declarations and accompanying files. The [machine-readable inventory](notices.jsonl) contains one row per release. Its `archive` path is relative to this directory and `tasks` lists the associated IDs. Upstream declarations and supplementary texts are preserved.
