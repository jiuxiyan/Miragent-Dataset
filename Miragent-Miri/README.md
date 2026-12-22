# Miragent Miri Dataset

The dataset contains **407 Rust program repair tasks in 406 input groups, with 455 official configurations**. Submit one repaired Rust entry file per task. The program must return normally under every assigned configuration and preserve the interfaces and behavior required by the task.

**Give the method under evaluation only the contents of [inputs/](inputs/).** Export or mount them in an isolated directory. Exclude `upstream/`, the task index, configuration table, evaluation tools and repository history. The original comments and expected diagnostics in the upstream files may identify the error location.

## Read and submit tasks

Run the [evaluation CLI](../evaluation/miri/README.md) at the repository root. Choose a new export directory outside the repository.

```sh
python3 -I -B evaluation/miri/dataset.py verify
WORK=$(mktemp -d)
WORK=$(cd "$WORK" && pwd -P)
python3 -I -B evaluation/miri/dataset.py export --out "$WORK/inputs"
```

1. Read [inputs.jsonl](inputs/inputs.jsonl) one record at a time. The full inventory runs from M-001 through M-407. Resolve `entry` relative to the export root and the single path in `editable` relative to the task directory.
2. Read `REQUIREMENTS.md` in each task directory. Submit the complete UTF-8 text of the entry file. Preserve the declared interfaces, core operations and read-only modules. See the [requirements](inputs/M-017/REQUIREMENTS.md) and [entry file](inputs/M-017/src/main.rs) for M-017.
3. Keep the directory layout intact. M-296 uses `src/nested/main.rs`. M-305, M-306 and M-322 use `src/nested/nested/main.rs`. Each of these four tasks has five read-only files in `utils/`. Every other task uses `src/main.rs`.

Organizers should split the dataset by `input_group`. M-252 and M-336 share one input group. Use the same candidate selection record, status and source for both, and measure each task separately. Each remaining input group contains one task.

## Evaluation

The evaluator uses [semantic tests](../evaluation/miri/runner/fixtures/) and [behavioral observation rules](../evaluation/miri/runner/rules/). For example, [M-017](../evaluation/miri/runner/fixtures/M-017/) includes inherited tests, preservation tests and independent clients. Follow the [setup and measurement instructions](../evaluation/miri/runner/README.md). The input export excludes the tests.

## Public verification files

| File | Contents |
| --- | --- |
| [index.csv](index.csv) | One row per task with its `id`, category, input group, platform and evidence class. Resolve `source` relative to `upstream/` and `entry` relative to `inputs/`. The `ui_count` column gives the number of configurations and `ui_slots` lists their identifiers separated by vertical bars. |
| [configurations.jsonl](configurations.jsonl) | One row per `slot` with the `revision`, additional `flags`, `target` platform, ordered `arguments` and relative path to the upstream `stderr` file. |
| [upstream/](upstream/) | Original Rust source files, corresponding official `.stderr` files, five shared helper modules and licenses. |

There are 361 tasks with one configuration and 44 with two. M-109 and M-110 have three each. M-047 uses `i686-unknown-linux-gnu`. The other 454 configurations use `aarch64-apple-darwin`. An unnamed revision is recorded as `default`.

The `dual` class covers 82 tasks that compare the original and repaired programs on inputs where both have defined behavior. The `specified` class covers 325 tasks that check repaired behavior against an independent specification. Findings apply to the registered inputs and configurations.

The configuration table records SHA-256 digests of the original source, method input and expected diagnostic file bytes in `source_sha256`, `input_sha256` and `expected_sha256`, respectively. Official arguments use upstream relative paths and the placeholders `OUT` and `SYSROOT` for the output directory and system root. Recompute `arguments_sha256` as follows.

```python
import hashlib
import json

payload = json.dumps(arguments, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
```

## Source and licenses

The tasks come from a [pinned revision of rust-lang/miri](https://github.com/rust-lang/miri/tree/2cab98f640cf916892286079ba58949d71fc639b/tests/fail). Method inputs omit line comments and retain original line numbers. The upstream files are available under the [MIT](upstream/LICENSE-MIT) or [Apache-2.0](upstream/LICENSE-APACHE) license. The export includes both license texts.
