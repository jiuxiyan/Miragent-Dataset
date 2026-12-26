# Miragent Miri

This suite contains **1,115 repair tasks**. All 407 original tasks and 708 variants participate in one evaluation. All 407 parents have a variant. The [index](index.csv) covers 406 scoring families and 309 isolation groups. It lists each editable Rust entry point, relative to the task directory.

[Browse the inputs](inputs/) · [File inventory](files.jsonl) · [Check bindings](configurations.jsonl) · [Evaluation](../../evaluation/combined/) · [Dataset guide](../)

## Export one task

From the repository root, choose a new path outside the checkout.

```sh
python3 -IB dataset.py export --dataset miri --id M-001-v01 --out ../miri-example
```

Read the exported `inputs.jsonl`, the task's `REQUIREMENTS.md` and the Rust files. Submit the complete UTF-8 entry file under the same task ID and relative path. Some entries are nested below `src/`. Support files, requirements and task metadata are read-only. Credits require all registered target and semantic checks. The suite schedules 1,260 target configurations and 12,765 semantic executions, including repetitions.

Two pairs have shared visible entries with distinct contracts. Select identical sources or explicit states for both `M-252` and `M-336`, and likewise for `M-252-v01` and `M-336-v01`. Measure each contract separately. Put related examples in the same fold. The [split policy](../#splitting) also groups closely related entries.

## Provenance

Each `parent_id` points to an [original Miri case](../../Miragent-Miri/index.csv). Original source files and archived diagnostics live in the [upstream snapshot](../../Miragent-Miri/upstream/). This release changes entry files for derived tasks and keeps their parents' support files, editions and task constraints. The [Apache](inputs/LICENSE-APACHE) and [MIT](inputs/LICENSE-MIT) texts accompany the inputs. Keep the upstream snapshot, diagnostics, dataset index, evaluator and other tasks out of method context.
