# Run the Real-world fr-8 evaluator locally

This directory contains [all 251 semantic checks](semantic/README.md), build manifests, the runner and the [target handoff rules](targets/README.md). For each task the evaluator applies the [fr-8 selection rules](../P5.145/PROTOCOL.md), restores the selected edits to the original package and measures the candidate in a separate directory. Logical profile IDs come from the registry. The evaluator records the actual compilers, operating system, SDK, rebuilt support tools and process calls separately.

**Keep the method isolated.** This directory contains test source and assertions. Give the method only the current task’s [export](../README.md#export-method-inputs). Retain the repository and measurements on the evaluator side. Run reviewed submissions in a separate disposable environment without personal data or credentials.

## Setup

Run commands from the repository root. Static verification and offline rescoring use the Python 3.9+ standard library. Measurement requires Apple Silicon macOS, Xcode Command Line Tools, Rustup, Rosetta and the system `sandbox-exec`. Native Linux and Windows execution has not been validated.

~~~sh
R=evaluation/realworld/runner
WORK=$(mktemp -d)
WORK=$(cd "$WORK" && pwd -P)
python3 -IB "$R/run.py" verify
python3 -IB "$R/setup.py" --runtime "$WORK/runtime"
python3 -IB "$R/run.py" doctor --runtime "$WORK/runtime"
~~~

`setup.py` installs missing [pinned toolchains](compilers.json) through Rustup, fetches crates.io archives from lockfiles, checks SHA-256 and builds Xargo and the old and current Miri sysroots outside the checkout. The `nightly` route requires binaries matching `nightly-2025-12-23`. The manifest lists the other versions from 2020 through 2025. Reuse the runtime directory across runs and use canonical absolute paths.

Add `--offline` to setup to restrict it to installed toolchains, Cargo caches and packages in `runtime/cache/<crate>-<version>.crate`. Each build sees dependencies selected by its lockfile. Candidate processes run without network access and have restricted write access to the staged client and candidate sources. The runner checks input digests before and after measurement. The optional `--strict` mode also checks historical host and support files. Even build paths embedded in older sysroots can affect these comparisons.

## Calibrate on original packages

Check the installation and semantic clients without submitting a patch. Repeat `--id` to select specific tasks.

~~~sh
python3 -IB "$R/run.py" calibrate --runtime "$WORK/runtime" --out "$WORK/smoke" --id R-001
python3 -IB "$R/run.py" calibrate --runtime "$WORK/runtime" --out "$WORK/calibration" --jobs 3
~~~

Full calibration measures all 251 checks on the original source for 119 tasks. Expect all 248 preservation checks to pass. One correction in R-061 should report a behavior change, and one each in R-096 and R-097 should report a wrong result. The `unexpected` list in `calibration.json` should be empty. Any unexpected result makes the command fail. Calibration runs no model or external targets and produces no method score.

## Measure submissions

Set `HISTORY` to the sealed fr-8 history file on the evaluator. Choose `--jobs` from 1 through 4 to control the number of tasks processed concurrently. The default is 1. Check the request before measurement.

~~~sh
python3 -IB evaluation/realworld/dataset.py prepare --histories "$HISTORY" --out "$WORK/request.json"
python3 -IB "$R/run.py" measure --runtime "$WORK/runtime" --histories "$HISTORY" \
  --out "$WORK/run" --jobs 2 > "$WORK/receipt.json"
~~~

By default the runner executes every semantic check for each delivered candidate and any available in-package targets. Add `--semantic-only` to run just the semantic checks. Only candidates in the `delivered` state enter execution. Use a fresh output directory for each run.

Official scoring requires 456 target configurations and 119 semantic slots. The six configurations for R-105 run locally. For the other 450, an independent evaluator must supply measurements for the same request. Local semantic results leave missing targets unresolved. Set `TARGET_STORE` to the [independent evaluator’s target store](targets/README.md#independent-evaluator-handoff), obtain `TARGET_PIN` through a separate trusted channel and run the following command.

~~~sh
python3 -IB "$R/run.py" measure --runtime "$WORK/runtime" --histories "$HISTORY" \
  --targets "$TARGET_STORE" --targets-pin "$TARGET_PIN" --out "$WORK/with-targets" --jobs 2
~~~

## Inspect and rescore

| File | Contents |
|---|---|
| `request.json` | Candidate, task, trial and requirement identities |
| `semantics.json` | Per-task semantic results, component verdicts and `semantic_rate`, independent of targets |
| `score.json` | Original fr-8 score report with `rate`, `group_macro_rate` and unresolved tasks |
| `store/manifest.json` and `store/objects/` | Observations from this run and raw streams indexed by digest |
| `measurement.json` | Runner and environment identities, per-task call digests, target provenance and both report digests |

`semantic_rate` uses all 119 tasks. A task contributes to the numerator only if every semantic component passes. Confirmed absence of a patch, method timeout and invalid edits count as failures. A missing task or a missing valid semantic measurement leaves the rate `null`. The official repair rate also requires all targets to pass. `component_outcomes` counts only components for which the runner received verdicts.

The operator supplies `pin` and `audit_pin` from `receipt.json` to the reviewer through a trusted channel. Use the same repository revision and history file. The first digest checks the score store. The second also checks the runner record and the two reports.

~~~sh
python3 -IB "$R/run.py" score --histories "$HISTORY" --run "$WORK/run" \
  --pin "$PIN" --audit-pin "$AUDIT_PIN"
~~~

For the standalone fr-8 score, run `python3 -IB evaluation/realworld/dataset.py score --histories "$HISTORY" --evaluator "$WORK/run/store" --pin "$PIN"`. Neither rescoring command reruns Rust.
