# Local Miri evaluation runner

This directory contains the tests for all 407 tasks, rules for observing entry points and behavior, a source patch for the observer, and build scripts. It accepts the [standard submission format](../README.md#submission-format) and calls [scoring.Round](../scoring.py) directly. Each local build has its own measurement and report identities. The runner needs no previous evaluator checkout, historical store or reference implementation.

**Keep the experiment isolated.** Give the method only the separately exported inputs. Freeze the method version and final submissions before inspecting the tests, observation rules or expected values in this directory. These materials are public, so test secrecy cannot rule out adaptation to the evaluator.

## Verify and install

Run the commands below at the repository root. The `verify` and `score` commands require only Python 3.9 or later and its standard library. Verification checks task IDs, upstream inputs, target configurations, semantic modules, observation points, clients and arguments against the public plan.

A full submission schedules 5,013 executions across five categories.

| Category | Executions |
| --- | ---: |
| Official targets | 455 |
| Inherited tests | 581 |
| Preservation tests | 1,737 |
| Entry observations | 455 |
| Independent behavior observations | 1,785 |

```sh
R=evaluation/miri/runner
WORK=$(mktemp -d)
WORK=$(cd "$WORK" && pwd -P)
python3 -IB evaluation/miri/dataset.py verify
python3 -IB "$R/run.py" verify
```

Measurement requires macOS on Apple Silicon, Xcode Command Line Tools, rustup, the system `sandbox-exec`, `tar`, `patch` and `curl`. Use trusted submissions in a dedicated account or on an isolated machine. Test processes run with networking disabled and retain the account's local file permissions. Keep untrusted submissions off personal workstations.

```sh
python3 -IB "$R/setup.py" --runtime "$WORK/runtime"
python3 -IB "$R/run.py" doctor --runtime "$WORK/runtime"
```

Online setup installs `nightly-2026-03-02` with `miri` and `rust-src` and checks the [pinned environment](../environment.json). It verifies the Rust source archive for commit `80381278a08582356c13b0f52af92d27c567c230` and the corresponding `rustc-dev` archive, applies the [observer patch](observer/observer.patch) to a local copy and checks [individual source digests](observer/sources.json). It builds the observer and [source span parser](spans/src/main.rs) with locked dependencies, then prepares Miri sysroots for the host and `i686-unknown-linux-gnu`.

If the toolchain is installed and the Cargo dependencies are cached, you can run `python3 -IB "$R/setup.py" --runtime "$WORK/runtime" --offline --archives "$ARCHIVES"`. The archive directory must contain `rust.tar.gz` and `dev.tar.xz`. See [setup.py](setup.py) for download locations and checksums. Use a new runtime directory outside the checkout for each installation and retain the build tree and `runtime.json`. Differences in build paths can affect binary and library digests. The `doctor` command checks the build for changes and reports separately whether the sysroots match the archived digests.

## Measure and independently recompute scores

Put your [submission history](../README.md#submission-format) in `$WORK/history.json`. To try a single example, the following script submits the unchanged M-017 input to exercise target rejection. It contains no repair.

```sh
python3 -IB - "$WORK/history.json" <<'PY'
import json, sys
from pathlib import Path
suite = json.loads(Path("evaluation/miri/manifest.json").read_bytes())["formal"]
src = Path("Miragent-Miri/inputs/M-017/src/main.rs").read_text(encoding="utf-8")
history = dict(schema="miragent-miri-407-histories/1", suite=suite,
               run="unchanged-017", method=dict(version="control", policy="unchanged"),
               submissions=[dict(id="M-017", state="delivered", source=src,
                                 selection=dict(attempt=1))])
with open(sys.argv[1], "x", encoding="utf-8") as out:
    json.dump(history, out, ensure_ascii=False)
PY
```

```sh
python3 -IB "$R/run.py" measure --runtime "$WORK/runtime" \
  --histories "$WORK/history.json" --out "$WORK/result" > "$WORK/receipt.json"
cat "$WORK/receipt.json"
PIN=$(python3 -IB -c 'import json,sys; print(json.load(open(sys.argv[1]))["pin"])' "$WORK/receipt.json")
python3 -IB "$R/run.py" score --histories "$WORK/history.json" \
  --run "$WORK/result" --pin "$PIN" > "$WORK/recomputed.json"
python3 -IB - "$WORK" <<'PY'
import json, sys
from pathlib import Path
root = Path(sys.argv[1])
report = json.loads((root / "recomputed.json").read_bytes())
assert report == json.loads((root / "result/score.json").read_bytes())
print(report["outcomes"])
PY
```

- `measure` executes only `delivered` submissions. Choose a new output directory outside the checkout. The default is serial execution. Use `--jobs 2` through `--jobs 4` to process different tasks concurrently. Each task retains the registered execution order. Missing tools or incomplete observations can leave a task unresolved.
- `measurement.json` records the release, runner, runtime, measurement and report identities. `request.json`, `audit.json` and `schedule.json` record the request and execution plan. The `runs/` directory holds build trees, raw output and observation streams. The evaluator writes the scoring store to `store/manifest.json` and the per-task report to `score.json`. Keep these artifacts and the submitted history on the evaluator side.
- The evaluator must deliver the `pin` from standard output to the reviewer through an independent channel. Recomputing the score requires the same code version, original history, `measurement.json`, `request.json`, `audit.json` and scoring store. This operation verifies the measurement bindings and recomputes the score without executing Rust. Never derive a trusted pin from the store under review.
- Use this runner's `score` command for local results. Local builds and historical measurements have distinct identities. The denominators remain 407 tasks and 406 groups. Any unresolved task leaves both overall rates undefined. The single-task example should yield one `target_rejected` and 406 `not_run` results.
- In [probes.jsonl](probes.jsonl), `bindings` records digests for the observation rule and any independent client files used by the task. See [rules/](rules/) for the observation logic and [fixtures/](fixtures/) for the Rust tests and clients. Upstream observer code is available under the [MIT](observer/LICENSE-MIT) or [Apache-2.0](observer/LICENSE-APACHE) license.
