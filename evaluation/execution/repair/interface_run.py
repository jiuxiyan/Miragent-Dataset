"""In-memory interface tests for every selected input. Never calls a repair method or measures a patch."""

from population import *
from dataclasses import asdict
import score as sc
import method_bridge as mb
import fr_core as fr


def probe(t, lib):
    i = t["a_id"]
    files = mb.boundary(t)
    n = min((k for k, v in files.items() if v["editable"]), key=lambda k: (files[k]["lines"], k))
    raw = controlled(mb.INPUT / i / n)
    initial = raw.decode()
    row = files[n]["editable"][0][0] - 1
    lines = initial.split("\n")
    lines[row] += " "
    sample = "\n".join(lines)
    tree, inputs = mb.package(i, [n])
    baked = inputs[n].split(b"\n")
    baked[row] += b" "
    tree[n] = sha(b"\n".join(baked))
    obj = lib.FixHistory(n, "", initial, lib.MiriReport(passed=False))
    for a, text, yes in [(1, sample, True), (2, "", False)]:
        status = lib.FixStatus.MIRI_PASSED if yes else lib.FixStatus.COMPILE_ERROR
        obj.attempts.append(
            lib.FixAttempt(a, lib.FixPlan(), initial, text, lib.MiriReport(passed=yes), status)
        )
    require(mb.select(obj)[1] == 1 and obj.final_code == sample, "unexpected final code")
    return obj, fr.mark(tree)


def verify(root, create=False):
    tasks = sc.suite("fr-6")
    names = sorted(keyed(tasks))
    libs = methods(root)
    require(libs == get(73, "method.json"), "unexpected interface version")
    paths = [
        root / "halurust/models.py",
        root / "Miragent-main/artifact/miragent/models.py",
        root / "Miragent-artifact-anonymous/miragent/models.py",
    ]
    rows = []
    for p, cfg in zip(paths, libs["methods"]):
        lib = mb.load_model(p, cfg["interface"], cfg["model_digest"])
        run = fr.mark(["interface-test-only", cfg])
        doc = dict(schema=fr.SCHEMA, suite=sc.RELEASES["fr-6"][1], run=run, submissions=[])
        expected = {}
        for t in tasks:
            i = t["a_id"]
            typed, tree = probe(t, lib)
            result = mb.consume(t, run, [typed])
            require(
                result["source"] == tree and result["state"] == "delivered",
                "typed history changed projection",
            )
            expected[i] = result
            doc["submissions"].append(dict(a_id=i, histories=[asdict(typed)]))
        roundtrip = sc.read_json(encoded(doc))
        _, bound = sc.submit(tasks, roundtrip)
        require(expected == bound, "history transfer changed candidate")
        request = sc.plan(tasks, run, bound)
        require(
            len(request["requests"]) == len(tasks)
            and not request["pending"]
            and not request["method_failures"],
            "wrong assignment",
        )
        blank = sc.score(tasks, roundtrip)
        require(
            blank["rate"] is blank["group_macro_rate"] is None
            and blank["unresolved"] == names
            and blank["failed"] == blank["fixed"] == 0
            and all(v["rate"] is None for v in blank["by_calibration"].values()),
            "test patch was counted",
        )
        rows.append(
            dict(
                interface=cfg["interface"],
                tasks=len(tasks),
                matching_trees=len(expected),
                matching_serialized_bindings=len(bound),
                missing_evaluator_unresolved=len(blank["unresolved"]),
                requests=len(request["requests"]),
                method_trials=0,
                fixture="whitespace_edit_only",
            )
        )
    publish(88, {"interfaces.csv": table(rows)}, create)
    return rows


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--methods", type=Path, required=True)
    p.add_argument("--create", action="store_true")
    a = p.parse_args()
    print(verify(a.methods, a.create))
