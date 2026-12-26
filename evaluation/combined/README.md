# Evaluation protocol for Miragent v2

Use [`dataset.py`](../../dataset.py) from the repository root. This entry point prepares, measures and scores one frozen selection per benchmark. The [data guide](../../datasets/) covers exports, folds and provenance. See [validation](../../datasets/VALIDATION.md) for the scope of the checks.

## 1. Verify the release

```sh
python3 -IB dataset.py verify --deep
python3 -IB evaluation/combined/test_release.py
```

Verification, export, preparation and offline scoring require Python 3.9+ and use only its standard library. Keep the code and data from one trusted Git commit together. The [manifest](../../datasets/manifest.json) fixes the data version. The combined runner binds its code digest to each selection. Recompute the selection after any change of runner, task set or method.

## 2. Freeze the method's selection

Run the repair method in a separate environment using only its [allowed files](../../datasets/#choosing-input-files). The submission directory contains complete UTF-8 files under `<task_id>/<relative_path>`, one selected candidate per task. Do not supply diffs, scores, test outputs, Cargo manifests or additional files.

```text
miri-submission/
  M-001-v01/src/main.rs
  M-296-v01/src/nested/main.rs

realworld-submission/
  R-001-v01/src/array_queue.rs
```

- **Miri** requires the complete entry file at the path in [the index](../../datasets/Miragent-Miri/index.csv). Preserve support files and `REQUIREMENTS.md` if included. Matching export metadata and licenses are optional. Both members of each [shared pair](../../datasets/Miragent-Miri/) must have the same selection or be omitted together.
- **Real-world** accepts complete replacement files for one or more visible Rust paths. Unsubmitted files stay as presented for that task. Editing permissions are derived from the parent boundary and the actual variant changes. The evaluator restores protected bytes from the archive before building. Each Real-world task has its own selection, including the seven pairs with shared input.
- **Explicit abstentions** can be recorded separately with `--states` and a JSON object such as `{"M-002":"no_patch","M-003":"method_timeout"}`. Give each task files, one explicit state or neither. Missing tasks remain unresolved. To submit only states, point `--submission` at an empty directory.
- **Validation** rejects unlisted paths, symbolic links, invalid source encodings, conflicting states and altered read-only files. A structurally valid Real-world submission rejected by the fr-8 edit boundary receives `invalid_edit` for that task. A broken input projection or inconsistent catalog stops evaluation.

Choose a short method version starting with an ASCII letter or digit. It can contain letters, digits, periods, hyphens and underscores. For example, set `M_SUB` and `R_SUB` to the two submission directories, then run the corresponding commands. All output paths must be fresh and outside the checkout.

```sh
WORK=$(mktemp -d)
WORK=$(cd "$WORK" && pwd -P)
python3 -IB dataset.py prepare --dataset miri --method method-v1 \
  --submission "$M_SUB" --out "$WORK/m-plan"
python3 -IB dataset.py prepare --dataset realworld --method method-v1 \
  --submission "$R_SUB" --out "$WORK/r-plan"
```

Save each returned `plan_pin` independently of the plan. For the examples below, use the corresponding value as `M_PLAN_PIN` or `R_PLAN_PIN`. The plan contains the frozen source files, explicit choices, restored source digests, release, task set, method, nonce and mapping from combined IDs to runner requests. Protect it as evaluator material.

The default populations contain 1,115 and 1,058 tasks respectively. Add `--original-only` to `prepare` for a separate 407 or 119 task experiment. A partial selection never shrinks the chosen population. A method should commit its choices before evaluation. Do not select a successful result across several measurement attempts.

## 3. Measure in isolation

Live measurement runs submitted Rust code. Use a separate disposable evaluation account or machine without personal files or credentials. Input validation alone cannot contain untrusted code. Use Apple Silicon macOS with Xcode Command Line Tools, Rustup and `sandbox-exec`. Cross-architecture Real-world checks require Rosetta. See the [Miri setup guide](../miri/runner/) and [Real-world setup guide](../realworld/runner/). The initial setup downloads and checks pinned dependencies.

```sh
python3 -IB evaluation/miri/runner/setup.py --runtime "$WORK/m-runtime"
python3 -IB evaluation/realworld/runner/setup.py --runtime "$WORK/r-runtime"

python3 -IB dataset.py measure --plan "$WORK/m-plan" --pin "$M_PLAN_PIN" \
  --runtime "$WORK/m-runtime" --out "$WORK/m-run" --jobs 2
python3 -IB dataset.py measure --plan "$WORK/r-plan" --pin "$R_PLAN_PIN" \
  --runtime "$WORK/r-runtime" --out "$WORK/r-run" --jobs 2
```

Set up only the runners you need. `--jobs` accepts 1 through 4. Use `--strict` for additional historical host checks on Real-world. A plan with no deliverable candidates needs no runtime. Retain every returned `receipt_pin` independently of the run folder.

### How tasks bind to tests

A wave contains at most one submission for each inherited parent contract. The runner can therefore use its original task namespace. Each mapping identifies the full task, wave and unique run that produced a measurement. The scorer rejects a receipt for another task, candidate, wave or plan. Score the complete selection through the combined entry point. A parent runner's intermediate score has the original denominator and is not a v2 result.

For Miri, the [existing runner](../miri/runner/) checks the selected source against all registered plans for its parent, including repetitions and entry requirements. For Real-world, the [fr-8 runner](../realworld/runner/) restores the original package and applies the candidate on top of the variant, checking source trees before and after execution. All semantic components and target configurations for a candidate must refer to that same selection.

### External Real-world targets

The public runner executes the semantic checks and the in-package targets for `R-105` and its variants. The other 3,969 target configurations require an authorized evaluator with the corresponding clients. A public-only measurement reports the semantic outcome and missing target slots for each submitted task. Do not treat a semantic pass as a full repair.

Each `waves/wave-NNN/request.json` in the prepared Real-world plan is an exact fr-8 request. Its sibling `mapping.json` maps each parent ID to the selected v2 ID. Provide the evaluator with the frozen plan, trusted plan pin and relevant submission bytes. Only consume [target-only stores](../realworld/runner/targets/) for these exact requests. Stores must retain the request, source, task, trial, binding, slot and referenced output bytes. The public runner verifies these and measures semantics itself.

An external bundle contains one directory per supplied wave. Each includes `manifest.json` and its referenced objects. At the top level, `targets.json` maps the plan pin and wave names to SHA-256 digests of the corresponding manifest file bytes. This is a schematic example with digest placeholders.

```json
{
  "plan_pin": "<trusted plan_pin>",
  "waves": {
    "wave-001": "<SHA-256 of wave-001/manifest.json>"
  }
}
```

To include the bundle, supply `--targets "$BUNDLE" --targets-pin "$TARGETS_PIN"` to `measure`, where `TARGETS_PIN` is the independently supplied SHA-256 of `targets.json`. Missing waves stay subject to the same completeness rule. Prior calibration runs, local compatibility measurements and results for the parent or another variant are not substitutes for fresh target evidence.

## 4. Recompute the score

For each benchmark, use the `receipt_pin` returned by its measurement. Offline scoring reads the sealed selection, rechecks the wave and runner stores, reconstructs outcomes and compares them to the saved score. No Rust compiler or evaluation runtime is needed for this step.

```sh
python3 -IB dataset.py score --run "$WORK/m-run" --pin "$M_RECEIPT_PIN"
python3 -IB dataset.py score --run "$WORK/r-run" --pin "$R_RECEIPT_PIN"
```

Use `--full` with `measure` or `score` to print all task outcomes. The run also contains `score.json`. A digest checks integrity against a trusted value. It does not authenticate the operator that supplied it. Never accept a candidate's own score or obtain a trusted pin from an untrusted result folder.

| Outcome | Scoring consequence |
| --- | --- |
| Pass on every required check | One solved task |
| Definitive rejection with complete evidence | Zero credit |
| `no_patch`, `method_timeout`, `invalid_edit`, `unchanged`, `reverted_to_parent` | Zero credit, no execution |
| Absent submission or unresolved measurement | Remains in the denominator, overall rates withheld |

An exact return to an original parent is detected using the complete restored source or the displayed file set. This also handles English display names that can differ from the upstream bytes. Submitted files that leave the current input unchanged receive zero credit.

### Reporting

`rate` is solved tasks divided by all tasks in the chosen population. `group_macro_rate` first computes a rate within each `family_id` and then averages those rates equally. For an unresolved population, both rates are `null`. The lower bound assumes that every unresolved task fails. The upper bound assumes all of them pass. The same calculation is applied within each family for `group_macro_bounds`. `strata` provides descriptive original and variant subtotals from the same run.

Report the two benchmarks separately. Record the Git commit, public manifest digest, task set, runner and runtime identities, method version, selection policy, task-level outcomes, counts of unresolved tasks and any access to test data. Keep controlled materials, candidate sources and raw run folders out of public reports.
