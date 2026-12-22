# Real-world target checks

[Evaluation guide](../../README.md) · [Configurations](../../P5.145/requirements.csv) · [Target registry](../../P5.139/targets.jsonl) · [Cohort L execution registry](../../P5.139/target_controls.jsonl) · [Semantic checks](../semantic/README.md)

The 119 tasks cover 172 goals and **456 target configurations** shared by fr-7 and fr-8. The public runner can execute six configurations for R-105. The other 118 tasks need independent measurements for 450 configurations on the same candidates. If any required measurement is missing, the candidate remains unresolved. Target and semantic verdicts are separate.

| Provenance | Tasks | Goals | Configurations | Availability |
|---|---:|---:|---:|---|
| Cohort A | 90 | 132 | 256 | Independent evaluator. The target registry draws on 223 historical records, 31 controlled receipts and two compatibility pairs |
| External tests for cohort L | 28 | 39 | 194 | Independent evaluator. Each configuration also records the test count and digests of the name inventory and execution parameters |
| In-package unit test for R-105 | 1 | 1 | 6 | Runs the integer-format test in the candidate project under SB and TB with three fixed seeds each |

## Public execution and verification

The [entry point](__init__.py) checks the complete registration of every slot. R-105 uses the [original package](../../../../Miragent-RealWorld/sources/postscript-0.13.2.crate) and [registered lockfile](../semantic/cases/R-105/inherited/Cargo.lock). The evaluator restores the candidate in a separate directory, verifies the test module byte for byte against the original package and executes the registered command and options. The semantic check excludes this target and verifies the other four tests.

The [Cargo runner](cargo.py) also handles the 34 inherited cohort L semantic checks. It disables network access and verifies tool binaries, lockfiles, candidate trees and test inputs. Default remeasurement retains the [registered profile IDs](environments.json) and records the actual local environment separately. Strict mode additionally checks the host, SDK, relevant legacy support files and cross-architecture dependencies. A compatible execution does not establish byte-for-byte reconstruction of the historical host.

Run the following offline check from the repository root. It verifies both target sets, the in-package test and configuration digests. It checks that inconsistent registrations are rejected and that both parsers keep external checks unmeasured. It does not build or run candidates.

~~~sh
python3 -I -B evaluation/realworld/runner/targets/test_targets.py
~~~

## Independent evaluator handoff

The [merge entry point](../evaluate.py) accepts target measurements for the same fr-8 request. After the method finishes and the evaluator seals candidate selection, use the [handoff protocol](../../P5.145/PROTOCOL.md) to obtain task, trial, candidate tree and slot identities. Send the target directory and the SHA-256 of its raw `manifest.json` bytes through independent trusted channels. Supply them with `--targets` and `--targets-pin`. A complete controlled evaluation can also go directly to the matching protocol’s score command.

| Object | Required checks |
|---|---|
| `manifest.json` | Exactly `schema`, `suite`, `run`, `request` and `observations`. The request digest covers the canonical JSON of the complete `prepare` result |
| Target record | Exactly `a_id`, `task`, `trial`, `source`, `slot`, `binding` and `measurement`. At most one row per slot per delivered candidate. The target store cannot contain `heldout` |
| Observed state | `state=observed`, `engine=miri` and `stage=run` or an attributable `build` failure. Check `checks_intact`, `compiled_tree`, `after_tree` and `check_binding` |
| Test identity | Match `profile`, `environment`, `client`, `selector` and `lock`. Cohort A requires actual digests even when a historical environment or lock was unspecified. Cohort L also checks `recipe` and, for successful runs, the actual count and multiset of test names |
| Process and objects | Record `code`, `stdout`, `stderr` and `postcondition`. Store nonempty raw streams under `objects/<digest>` using lowercase SHA-256. An empty stream uses the digest of zero bytes |
| Missing or unresolved | Only `state` and `report`, the digest of a nonempty report. Without an independent receipt, the merge entry point records a missing measurement. Calling this module alone returns `not_run`. Neither outcome counts as a pass |

The scorer checks [target identities](../../rw119/fr7.py) and [raw streams](../../rw119/score.py) individually. Never reuse measurements across requests, candidates or suite versions. Historical comparisons, unit tests and semantic passes cannot fill a missing target slot.
