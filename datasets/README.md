# Miragent v2 data guide

The release has two suites. Within each suite, originals and accepted variants are evaluated together. They share a protocol and task denominator. Report the two suites separately.

| Suite | Originals | Variants | Total tasks | Parents with variants | Families | Inputs¹ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [Miri](Miragent-Miri/) | 407 | 708 | 1,115 | 407 | 406 | 1,113 |
| [Real-world](Miragent-RealWorld/) | 119 | 939 | 1,058 | 112 | 111 | 1,051 |

¹ Distinct Miri entry sources or Real-world visible file sets, grouped within the registered split unit. Sharing an input does not collapse two test contracts into a single task. The task count includes related transformations of existing bugs. It should not be interpreted as the number of independent defects.

[Manifest](manifest.json) · [Methods](METHODS.md) · [Checks and limitations](VALIDATION.md) · [Evaluation protocol](../evaluation/combined/) · [Repository home](../)

## Choosing input files

Use `python3 -IB dataset.py export` at the repository root. It verifies registered file digests and writes to a fresh directory outside this repository. The following commands export a full suite, one task and a selected fold.

```sh
WORK=$(mktemp -d)
python3 -IB dataset.py export --dataset miri --out "$WORK/miri"
python3 -IB dataset.py export --dataset realworld --id R-001-v01 --out "$WORK/one"
python3 -IB dataset.py export --dataset realworld --fold 3 --out "$WORK/fold-3"
```

Repeat `--id` for a set of IDs. Use `--original-only` to limit a suite to original IDs. Exporting a subset does not change the denominator used by the scorer. `prepare --original-only` selects the original-only scoring population. Do not mix results from these modes.

**Input isolation.** Provide a method just the exported material for its task. A task's ID can be used for routing. Keep provenance, other variants, contracts, archive files, the evaluator, Git history and run directories outside the method environment. If exporting several Miri tasks for storage, use single-task exports when presenting tasks so the shared metadata file is filtered. Do not place evaluation examples, derived variants or their solutions in retrieval or training data used in the same evaluation. Document any access to public tests.

## Reading the catalog

Original IDs such as `M-001` and `R-001` match the [parent release](https://github.com/jiuxiyan/Miragent-Dataset/tree/c66c50b734d74ba6a2aee55873878037c3f329d7). A suffix such as `-v01` names one admitted variant. Always use the complete task ID. Enumerate the catalog instead of guessing the number of variants per parent.

Each suite includes the following files.

| File | Purpose |
| --- | --- |
| `inputs/<task_id>/` | Complete method-visible view. Each variant contains all its files, including unchanged ones. |
| `index.csv` | Task and parent IDs, origin, scoring family, split unit, isolation group, fold, category, operator, check counts, input group and Miri entry path. |
| `files.jsonl` | One file map per task. Keys are paths relative to the task, values are SHA-256 digests of exact file bytes. |
| `configurations.jsonl` | One record per task with its own evaluation key, parent contract, target slots and bindings, public availability and semantic binding. The target list is mandatory across all configurations. |
| `README.md` | Suite-specific layout, edit rules, provenance and usage. |

`origin` is `original` or `mutation`. An empty `operator` belongs to an original task. `entry` is empty for Real-world because a repair may involve multiple Rust files. `input_group` names the first ID in a group of identical input views. Each `configuration` key binds the dataset, task ID, parent ID, visible tree, contract and obligations. Evaluate a candidate against the task for which it was selected.

### Splitting

Use the published `fold` column for five-fold experiments. Maintain all of the following constraints, including when creating custom splits.

- An original and every variant of that original have the same fold.
- A `family_id` is the scoring family. Families remain intact. Miri has 406 families and Real-world has 111.
- `split_unit` preserves the 406 original Miri input groups and 104 strict Real-world crate units. `isolation_group` additionally links related units, including detected near duplicates. Keep these 309 Miri and 97 Real-world groups intact.
- Identical inputs are kept together, including both Miri pairs and all seven Real-world pairs. The Miri protocol requires the same candidate for both members of a pair. Real-world retains separate selections for each contract.
- Use the same release for all partitions. Earlier optional folds are for historical reproduction and can place linked examples in different folds.

| Suite | Fold 1 | Fold 2 | Fold 3 | Fold 4 | Fold 5 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Miri | 223 | 222 | 224 | 223 | 223 |
| Real-world | 315 | 172 | 220 | 190 | 161 |

The fold sizes reflect indivisible groups. A split constrains known relationships. It cannot rule out every form of similarity or prior exposure.

## Rebuilding a public view

Check out the exact commit of interest and run `python3 -IB dataset.py verify --deep` and `python3 -IB evaluation/combined/test_release.py`. Verification rebuilds catalog fields and configuration identities from the original protocols, checks all file digests, compares the original subtrees with the parent inputs and checks fold constraints. Deep verification also reconstructs all Real-world edit boundaries, verifies both runners and runs the parent protocol regressions.

An export without `--id` or `--fold` recreates the complete standalone input view. Its `tree` value must equal the suite's `tree` in [manifest.json](manifest.json). The tree identifier is the SHA-256 of a canonical JSON map from relative paths to file SHA-256 values. Canonical JSON here uses UTF-8, sorted keys, no insignificant spaces and no trailing newline. The release identifier itself is the SHA-256 of the **file bytes** of `manifest.json`.

Construction-time reference overlays, external clients, intermediate trials and private review records are retained by the evaluator. Public verification reconstructs the released data and protocol bindings. Repeating the full admission procedure or measuring external targets requires evaluator access.
