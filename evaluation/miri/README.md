# Miragent Miri evaluation

This release fixes the denominator at **407 tasks and 406 input groups**. A task passes only when its submission passes every assigned official configuration and the semantic checks. [requirements.csv](requirements.csv) lists all 455 official configurations and 407 semantic requirements. See the [dataset guide](../../Miragent-Miri/README.md) for the task layout, licenses and platforms.

## Run an evaluation

Use the [local runner](runner/README.md) to build the evaluation environment, execute submissions and independently recompute scores. The repository includes [per-task tests](runner/fixtures/), [observation rules](runner/rules/), [probe definitions](runner/probes.jsonl) and [observer build materials](runner/observer/). The runner identifies the actual environment and report separately while retaining the same tasks, scoring rules and denominators.

## Export inputs

Run these commands at the repository root. Offline verification and export require only Python 3.9 or later and its standard library. Use a new directory outside the checkout and physical paths without symlink components.

```sh
WORK=$(mktemp -d)
WORK=$(cd "$WORK" && pwd -P)
CLI=evaluation/miri/dataset.py
python3 -I -B "$CLI" verify --deep
python3 -I -B "$CLI" summary
python3 -I -B "$CLI" export --out "$WORK/inputs"
```

The `verify` command checks [SHA256SUMS](SHA256SUMS) and recomputes the links between the manifest, sources, editable entry files, configurations and admission records. The `--deep` option also exercises scoring and handoff. Repeat `--id` on `export` to select individual tasks. Allow the method under evaluation to read only the exported inputs. Keep the evaluator, upstream material and repository history outside its environment.

## Submission format

The organizer collects the method's output in a UTF-8 JSON file named `$WORK/history.json`. Read `suite` from the `formal` field of `summary`. Choose a unique `run` of up to 80 characters, starting with a letter or digit and using letters, digits, periods, underscores or hyphens. Record the method version and the prespecified candidate selection policy in `method`.

This example checks handoff with a single task for which the method produced no patch. Its partial coverage leaves aggregate rates undefined.

```sh
python3 -I -B - "$WORK/history.json" <<'PY'
import json
import sys

with open("evaluation/miri/manifest.json", encoding="utf-8") as f:
    suite = json.load(f)["formal"]
history = {
    "schema": "miragent-miri-407-histories/1",
    "suite": suite, "run": "example-01",
    "method": {"version": "example-v1", "policy": "first candidate"},
    "submissions": [
        {"id": "M-017", "state": "no_patch", "source": None, "selection": {"attempts": 1}}
    ]
}
with open(sys.argv[1], "x", encoding="utf-8") as f:
    json.dump(history, f, ensure_ascii=False)
PY
python3 -I -B "$CLI" prepare --histories "$WORK/history.json" --out "$WORK/request.json"
python3 -I -B "$CLI" handoff --histories "$WORK/history.json" --request "$WORK/request.json" \
  --inputs "$WORK/inputs" --out "$WORK/bundle"
python3 -I -B "$CLI" score --histories "$WORK/history.json" --out "$WORK/preview.json"
```

Submit at most one record per task. Use a nonempty JSON object in `selection` to document how the method selected the candidate. For `delivered`, set `source` to the full entry file with LF line endings. For `no_patch` or `method_timeout`, set it to `null`. M-252 and M-336 share an input. Both must have identical selection records, states and source code. The evaluator measures each ID separately.

## Measurement and scoring

For a new run, use `measure` and `score` in [runner/run.py](runner/run.py). The [runner guide](runner/README.md) includes an executable example. The organizer retains the original export and history. The offline CLI only reads records and prepares files. It never executes submitted Rust.

The optional `handoff` command verifies the inputs and creates `request.json`, `audit.json` and `candidates/` for an independent evaluator. An evaluator using this interface must honor the exact request, tool identity and measurement version in [measurement.json](measurement.json) and the task definitions in [suite.json](suite.json). Use a separate evaluation workspace. If that evaluator supplies a matching `STORE` and a trusted manifest digest `PIN` through an independent channel, verify and score the store as follows.

```sh
python3 -I -B "$CLI" score --histories "$WORK/history.json" \
  --evaluator "$STORE" --pin "$PIN" --out "$WORK/score.json"
```

The local runner binds its own build to its measurements. Use the runner's `score` command for its stores. Earlier releases have different task, request and measurement identities. A store from another version cannot establish results for this release.

- `rate` is the number of passing tasks divided by 407. `group_macro_rate` first computes the pass fraction in each input group and then takes the unweighted mean over all 406 groups.
- `no_patch` and `method_timeout` count as failures. Missing submissions, missing measurements, evaluator timeouts and other unresolved results leave both aggregate rates `null`. A receipt with mismatched identities is rejected.
- `by_evidence` also reports the 82 `dual` and 325 `specified` tasks separately. Results apply to the registered configurations and observation points.

## Verification records

| Files | Purpose |
| --- | --- |
| [manifest.json](manifest.json), [tasks.jsonl](tasks.jsonl), [environment.json](environment.json) | Release identity, per-task entry files and execution environment |
| [admission.json](admission.json), [coverage.csv](coverage.csv), [heldout.jsonl](heldout.jsonl) | Admission records, coverage counts, test schedules and digests. The evidence digests and coverage proofs marked `historical` refer to the original admission checks. Current contract and schedule bindings reflect this release. |
| [validation.json](validation.json) | In this release, the full reference submission passed 407 tasks in 5,013 executions. Four additional control groups covered 133 executions. Two alternative repairs passed, and the evaluator rejected two behavior changes, two omitted operations and one unchanged input. All five scores matched independent recomputation. The historical scoring check covered ten controlled groups and 20,539 execution records. Two full positive groups passed all 407 tasks each. Two full negative groups failed all 407 tasks each. These controls validate the evaluator and do not measure model performance. |
| [isolation.json](isolation.json) | Input isolation checks. The evaluation tests are public and excluded from the input export. |

Reference repairs, completed submission histories, raw controlled observations and credentials are excluded from the release.
