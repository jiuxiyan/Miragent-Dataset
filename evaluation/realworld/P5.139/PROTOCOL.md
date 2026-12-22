# fr-7 histories, evaluation handoff and scoring

[Evaluation guide](../README.md) · [Suite](suite.json) · [Input masks](masks.jsonl) · [Targets](targets.jsonl) · [Cohort L execution registry](target_controls.jsonl) · [Semantic checks](heldout.jsonl)

## Method inputs

Give the method only the exported Rust library files for the current task. Keep the original encoding and line endings. Masked regions contain spaces. The evaluator restores protected bytes in memory. The export is a partial view of the project. Keep the repository, original packages, controlled clients, full tests, candidate measurements and evaluation feedback inaccessible to the method, its tuning process and its retrieval system.

Before each run, fix the method version, budget, parameters, random seed, retrieval sources and selection rule. Identify the run with the canonical JSON digest produced by [mark](../rw119/common.py). Seal histories before transferring them to the evaluator. Never use final scores to reselect candidates. Disclose any tasks used for tuning with the public repository or original archives, including their related source units.

## History file

Store a single UTF-8 JSON object containing exactly the following fields.

| Field | Value |
|---|---|
| `schema` | `miragent-fr-v1` from `suite.json` |
| `suite` | The fr-7 suite ID from the same file |
| `run` | Canonical digest of the run configuration |
| `submissions` | An array with at most one submission per `a_id`. An absent row is unresolved |

A submission with output contains only `a_id` and `histories`. The history list contains at most one entry per file, with `source_file`, `original_code`, `original_report` and `attempts`. Name the edited file in `source_file`. The bytes of `original_code` must match the exported view exactly and `original_report.passed` must be false.

Each attempt needs a nonempty `status` and a `fixed_code` string. The selector takes the last attempt marked `miri_passed` in submission order. That attempt must have `miri_report.passed` set to true. Contradictory reports cause rejection. If no attempt qualifies, the result is no patch. The method’s report only selects the candidate. Final scoring still requires independent measurements.

When the host confirms a timeout or no output, submit `a_id`, `state` and `method_receipt`. Use `method_timeout` or `no_patch` and provide the digest of the host record. Never convert a missing row into a no-output submission. Unchanged files, out-of-bounds edits and no patch count as failures. See [edit_core.py](../rw119/edit_core.py).

## Handoff

From the repository root, set `HISTORY`, `REQUEST` and `VAULT` to canonical absolute paths. `REQUEST` must be a new file. A trusted independent evaluator supplies `VAULT`. Obtain the SHA-256 of the raw `VAULT/manifest.json` bytes separately as `TRUSTED_DIGEST`.

~~~sh
D=evaluation/realworld/dataset_fr7.py
python3 -I -B "$D" prepare --histories "$HISTORY" --out "$REQUEST"
python3 -I -B "$D" handoff --submissions "$HISTORY" --request "$REQUEST"
python3 -I -B "$D" score --histories "$HISTORY" --evaluator "$VAULT" --pin "$TRUSTED_DIGEST"
~~~

On the trusted evaluator, [handoff.changed_cases(envelope, request, 'fr-7')](../rw119/handoff.py) yields the evaluation routes and changed files in memory. The ordinary commands produce or check identities and digests. The receiving evaluator verifies protected content and test integrity, then builds, runs and captures results in an isolated environment. Keep candidate execution out of the method environment and the checkout.

## Observation format

Each evaluation store contains `manifest.json` and `objects/`. Name nonempty streams and reports by lowercase SHA-256. Use the digest of zero bytes for an empty stream. The manifest contains only `schema`, `suite`, `run`, `request` and `observations`. The request digest covers the complete object returned by `prepare`. Canonical JSON uses sorted keys, compact UTF-8 encoding, unescaped non-ASCII characters and no trailing newline. Duplicate keys and nonfinite numbers are invalid.

Each observation contains exactly `a_id`, `task`, `trial`, `source`, `slot`, `binding` and `measurement`. The first six fields must match the same request. Submit at most one row per task and slot, and measure only delivered candidates.

| Measurement fields | Checks |
|---|---|
| `state`, `stage`, `engine` | Use `observed`, `run` or `build`, and `miri` or `semantic` as appropriate. Reserve `build` for confirmed build failures |
| `checks_intact`, `compiled_tree`, `after_tree`, `check_binding` | Tests are intact, the tree at compilation and after execution matches the candidate, and the requested check was used |
| `environment`, `profile`, `client`, `lock`, `selector` | Record the environment, profile, client, lockfile and selector. Match target identities to the registry. For held-out checks use the registered original-side context and the selector specified below |
| `code`, `stdout`, `stderr`, `postcondition` | Record process status, both raw stream digests and the assertion outcome. Compare exact-output checks with the approved output digest |
| Infrastructure error or inconclusive result | Supply only `state` and `report`. The latter is the digest of the actual error record. See `fr_core.UNRESOLVED` |

## Per-check validation

1. The suite ID distinguishes versions of the `miragent-fr-v1` history, request and observation formats. The evaluator checks streams against their object digests. Control records cannot stand in for method output. See [score.py](../rw119/score.py) and [fr7.py](../rw119/fr7.py).
2. Cohort A uses a single held-out measurement. Match the registered environment, profile and client. An unregistered historical environment or lock appears as `null` in the route. New trusted measurements still require actual digests. Use the parent binding as selector and compare the full output byte sequence.
3. Cohort L target measurements also carry the route’s `recipe`. Match the actual original-side lock, environment, client, profile and selector. Validate the test count and the digest of the multiset of names. Only R-100 and R-101 on their designated legacy profiles use the alternate interpreter log marker.
4. For cohort L, encode the semantic result as `{"state":"all_of","parts":[...]}` in route order. Each part is a full measurement with `engine=semantic`, the parent `check_binding` and its own `selector` and `recipe`. An unresolved part leaves the whole slot unresolved. A missing slot or part may carry an unresolved record with a report digest. R-105 excludes the overlapping target and still requires the other four tests.
5. Route IDs alone cannot establish execution. The evaluator must run the checks, record toolchains and test integrity, rule out extra edits and retain trusted digests independently.

## Scoring

A task succeeds only if the same candidate passes all target configurations and the complete held-out slot. When coverage is complete, `rate` is `fixed / denominator`. The evaluator averages within each group and then weights groups equally for `group_macro_rate`. Cohorts A and L also receive separate reports. Missing tasks, missing required measurements and infrastructure faults leave both rates `null` in the affected scope. Computing a rate on the measured subset would change the denominator.
