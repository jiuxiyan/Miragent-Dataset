# fr-8 evaluator handoff and evidence format

[Evaluation guide](../README.md) · [Offline entry point](../dataset_fr8.py) · [Registry](../rw119/semantic/release.py) · [Scorer](../rw119/semantic/scoring.py) · [Historical acceptance](acceptance.json) · [Regression tests](../rw119/semantic/test_release.py)

## Protocol and isolation

fr-8 is the default. The commands below work offline without executing a model, compiler, interpreter or submitted code. Use the [public runner](../runner/README.md) for measurements. Run commands from the repository root. The [fr-7 protocol](../P5.139/PROTOCOL.md) and [P5.139 catalog](../P5.139/README.md) describe the earlier version.

1. Before starting, fix the method version, parameters, random seeds, accessible materials, retrieval corpus, feedback channels, caches and selection rules. Provide only the exported sources for the current task. Keep the repository, clients, references, logs, controls, requests and results with the evaluator. Begin final evaluation only after selecting the candidate and sealing its history.
2. Both versions share [input masks](../P5.139/masks.jsonl), editable lines, original trees and target configurations. Preserve all 119 tasks in the denominator. For training or tuning by task, use the [strict units](units.csv). Never split one unit across sets. Report full-suite regressions separately from results on held-out tasks.
3. Use a separate build and test environment. Keep individual results, aggregate scores and errors out of retries, search, tuning and selection for the same run. If any of this information reaches the method, report the affected tasks and related source units separately and withdraw the claim of blind evaluation for that run.

## Commands

Set all path variables to absolute paths on the evaluator. Each output file must be new. Use the same sealed history for `prepare` and `score`. The `handoff` command verifies that the selected edits can be restored and match the request. It reports counts, IDs and digests.

~~~sh
D=evaluation/realworld/dataset.py
python3 -I -B "$D" suite
python3 -I -B "$D" prepare --histories "$HISTORY" --out "$REQUEST"
python3 -I -B "$D" handoff --submissions "$HISTORY" --request "$REQUEST"
python3 -I -B "$D" score --histories "$HISTORY" --evaluator "$VAULT" --pin "$TRUSTED_DIGEST"
~~~

- Use the four `miragent-fr-v1` fields `schema`, `suite`, `run` and `submissions`. Take the fr-8 ID from [suite.json](suite.json). Reject duplicate keys, unknown task IDs and cross-version records. Do not accept a method’s own test verdict as independent evidence. Supply the original `histories` or a documented `no_patch` or `method_timeout`. The inherited selection logic and input masks apply, with new task contracts and trial IDs. Earlier measurement manifests cannot be imported.
- Obtain `TRUSTED_DIGEST`, the SHA-256 of all bytes of the evaluator’s `manifest.json`, through a trusted external channel. A digest checks byte integrity. Establish evaluator identity independently. Without external results, omit both `--evaluator` and `--pin` to review delivery and unresolved tasks.
- A trusted evaluator can call `Round(envelope).changed_cases(request)` to retrieve recipes and edited bytes in memory. Treat edits as untrusted. The ordinary commands never write candidate trees. The per-task `checks` list contains every target and one `heldout` slot. Its `inherited` object retains the original recipe. Its ordered `supplements` list gives client and build identities without expected values or raw outputs.

## Measurements

The evaluation store contains `manifest.json` and an `objects/` directory addressed by SHA-256. Keep raw bytes for nonempty streams. Use the digest of zero bytes for empty streams. Paths must be canonical and free of redirects. The manifest contains exactly `schema`, `suite`, `run`, `request` and `observations`. Compute `request` from the complete `prepare` object using compact UTF-8 JSON, sorted keys, unescaped non-ASCII characters and no trailing newline. Reject duplicate keys and nonfinite numbers.

Each observation must contain exactly `a_id`, `task`, `trial`, `source`, `slot`, `binding` and `measurement`. Allow at most one observation per task and slot. Match each identity to the request and record the actual tree compiled and tested. A submission without a patch cannot have measurements.

| Scope | Required measurement |
|---|---|
| Targets | Use the [fr-7 target parser](../rw119/score.py) and [configuration checks](../rw119/fr7.py). Keep the binding, slot, client, selector and applicable profile fixed |
| Semantic slot | Exactly `state`, `inherited` and `supplements`, with `state=all_of`. Use the original measurement for `inherited`. The supplement count and order must match [heldout.jsonl](heldout.jsonl) |
| Inherited checks | Cohort A uses one measurement. Cohort L uses ordered `parts` with `state=all_of`. Both use the parent protocol’s binding and selectors |
| Additional checks | Each entry must supply all fields below. Its `check_binding` is the canonical digest of the corresponding complete supplement, never the outer slot or a neighboring check |
| Unresolved checks | A whole slot or an inherited measurement may carry only `state` and `report`. An unresolved supplement must also include `check_binding`. Valid states are `not_run`, `infra_error`, `evaluator_timeout`, `invalid_measurement` and `unresolved`. The report digest must identify a readable, nonempty report |

| Additional measurement fields | Validation |
|---|---|
| `state`, `stage`, `engine` | `observed`, either `build` or `run`, and `semantic` |
| `compiled_tree`, `after_tree`, `checks_intact` | Both tree IDs must equal the sealed candidate ID. The last field must be the Boolean `true` |
| `client`, `profile`, `environment`, `manifest`, `lock`, `registry`, `build`, `arguments`, `check_binding` | Match every route field. The original version determines the manifest, lock, toolchain, package set and build flags. The argument list must be empty. Calibration substitutions cannot serve as candidate measurements |
| `code`, `stdout`, `stderr`, `postcondition` | An integer exit code from 0 through 255, two independently verified raw streams and a Boolean postcondition |

Additional checks require a complete, ordered sequence of nonempty observations. Normal completion also requires the expected digest and postcondition. Attributable behavior changes, build rejections, abnormal termination and failed postconditions count as failures. Unsupported environments, timeouts, empty or truncated observations and inconclusive partial evidence cannot pass. Configuration mismatches, duplicate records, missing fields and candidate substitutions invalidate the manifest. An unresolved component leaves its slot unresolved. A missing required slot leaves the task unresolved.

## Scoring and review

A task earns credit once, only if all targets and semantic checks pass. No patch counts as failure. An unresolved requirement takes precedence over a known partial failure. The affected `rate` and `group_macro_rate` remain `null`. Report all 119 tasks and 111 groups, with separate breakdowns for cohorts A and L. The scorer retains the selection, grouping and missing-result rules, validates the additional evidence, and passes the combined outcome to the task decision. Outputs use fr-8 suite, request and trial IDs.

The [historical controlled replay](acceptance.json) fed archived reference outputs through the candidate parsers and independently checked both endpoint identities. For 14 maintainer revisions it used ordinary outputs measured in P5.123. That exercise produced no candidate trials or method score. Static checks on this release verify the historical summary and regression behavior. To compare protocols, use the same sealed candidate set and obtain complete, independently pinned measurements for each protocol. To return to fr-7, select its entry point and envelope. Never relabel or copy fr-8 evidence into fr-7.
