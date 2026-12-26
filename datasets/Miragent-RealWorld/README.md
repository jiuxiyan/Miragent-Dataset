# Miragent Real-world

This suite contains **1,058 repair tasks** from 119 originals and 939 variants. There are 111 scoring families. The 104 strict crate units are linked into 97 isolation groups. The [index](index.csv) includes an original or variant ID, parent ID, cohort, family, group and fold for each task. Cohort A or L always follows the parent.

[Browse the inputs](inputs/) · [File inventory](files.jsonl) · [Check bindings](configurations.jsonl) · [Evaluation](../../evaluation/combined/) · [Package notices](../../Miragent-RealWorld/NOTICES.md)

## Export one task

Run this command from the repository root with a new destination outside the checkout.

```sh
python3 -IB dataset.py export --dataset realworld --id R-001-v01 --out ../realworld-example
```

The exported Rust files are a masked library view. Their paths, whitespace and blank regions matter. A view on its own cannot be built as a full Cargo package. Return complete changed Rust files under the corresponding ID and relative paths. The evaluator restores protected bytes from the parent archive, reapplies the task changes and then applies the proposed repair to that task's editable lines. Unsubmitted files keep their variant contents.

## Evaluation scope

All 1,058 tasks use fr-8. The 2,250 semantic components are public. Of 4,071 target configurations, 102 are in-package checks for `R-105` and its 16 variants. The other 3,969 require matching external measurements. Receipt identity includes the exact request and submitted candidate. Missing checks leave the task unresolved. [Protocol details](../../evaluation/combined/) describe live execution, target receipts and offline scoring.

## Provenance and modifications

Use `parent_id` to find the upstream package in the [archive manifest](../../Miragent-RealWorld/notices.jsonl) and [license and notice index](../../Miragent-RealWorld/NOTICES.md). Original archive bytes and notices are retained. Visible files derive from the [original masked projections](../../Miragent-RealWorld/inputs/) including the English display changes documented [here](../../Miragent-RealWorld/#export-a-task). Each variant modifies one visible Rust file. Comparing its [file hashes](files.jsonl) with those of the parent identifies that file. See the [operator definitions](../METHODS.md). Keep archives, other tasks, metadata and evaluation material separate from the repair method.
