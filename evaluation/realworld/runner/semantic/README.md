# Real-world semantic checks

This directory belongs to the evaluator. The public clients contain concrete assertions. Keep them out of method inputs and candidate selection. Follow the [runner guide](../README.md) to set up an isolated workspace and seal histories before measurement. The method should receive only the current task’s export.

## All 251 components

| Scope | Count | Source and invocation |
|---|---:|---|
| Inherited cohort A | 90 | Run `cases/<ID>/inherited/main.rs` normally and compare the digest of the complete output |
| Inherited cohort L | 34 | 33 test invocations use 31 client files. R-105 uses a subset of its in-package tests. See [legacy.json](legacy.json) for arguments |
| Additional primary checks | 119 | Run each task’s `primary.rs` without arguments |
| Additional focused checks | 7 | Run the applicable task’s `focus.rs` without arguments |
| Additional correction | 1 | Run `ownership.rs` for R-061 without arguments |

Each client is bound to its digest in the [registered contract](../../P5.145/heldout.jsonl). For R-105, the runner lists the tests in the original package, identifies the excluded target by the digest of its name, checks the remaining four names and runs those four ordinary tests. In R-096 and R-097, each task reuses a client for a native preservation check and an interpreter correction check. The original sources should fail all three correction checks.

## Builds and evidence

- Each task’s `Cargo.toml` and `Cargo.lock` apply to its additional components. Inherited checks use the corresponding files in `inherited/` if present, otherwise the task-level files. For R-105 the candidate itself is the project. Every build uses the current candidate and locked dependencies. Runtime dependency updates are disabled.
- The old manifests for R-052, R-063 and R-065 declare additional historical binaries. Only `control_private` is provided and selected for those inherited checks. The old manifests for R-068 and R-078 lock registry releases. Cargo `paths` overrides point these dependencies to the candidate. The runner keeps the additional clients’ `--cap-lints=warn` setting so the transition from registry to path dependency does not promote warnings to build errors. Cargo metadata checks both the candidate and client entry point before each native build.
- [environments.json](environments.json) records historical environment IDs and tool digests. Default remeasurement pins build tools and dependencies. The current environment inventory identifies the host and rebuilt interpreter support files. Strict mode additionally checks the registered host and support files. A missing or mismatched required component prevents a pass.
- [verify()](bundle.py) statically checks task inputs, environments, ordering and counts. [measure(ctx, held)](__init__.py) builds and runs in a fresh workspace, reads current process status and raw streams, and returns the complete `all_of` object defined by the [fr-8 protocol](../../P5.145/PROTOCOL.md). Historical successes do not enter candidate verdicts. An unresolved component leaves the entire slot unresolved.
- Additional clients preserve their original argument handling for calibration. Candidate measurement always passes an empty argument list. This directory contains no separate calibration corpus, historical logs or reference repairs. Passing establishes only the listed behaviors. Official scoring also requires independent results for every target configuration.
