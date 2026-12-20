"""Test the handoff for all 114 inputs without invoking an evaluator or a model."""

from handoff import audit, prepare_envelope, sc, fr
from population import SCORES, Path, argparse, get, methods, os, publish, require, table
import method_bridge as mb
import compile_score as cs
from interface_run import probe
from compile_check import recorded_edit
from dataclasses import asdict
from copy import deepcopy


def refuse(fn):
    try:
        fn()
    except ValueError:
        return
    raise ValueError("modified request accepted")


def verify(root, create=False):
    meta = methods(root)
    require(meta == get(73, "method.json"), "method schema drift")
    lib = mb.load_model(root / "halurust/models.py", "test_handoff", meta["methods"][0]["model_digest"])
    suite = sc.suite("fr-6")
    run = fr.mark("handoff-test-only")
    submitted = []
    trees = {}
    for t in suite:
        sample, trees[t["a_id"]] = probe(t, lib)
        submitted.append(dict(a_id=t["a_id"], histories=[asdict(sample)]))
    a = dict(schema=fr.SCHEMA, suite=sc.RELEASES["fr-6"][1], run=run, submissions=submitted)
    b = dict(
        schema=cs.STATIC, suite=cs.SUITE, run=run, submissions=[recorded_edit(i) for i in sorted(SCORES)]
    )
    trees.update({q["a_id"]: q["source_only"] for q in get(87, "compiled.csv")})
    checks = []
    for data, version, expected in [(a, "fr-6", 110), (b, "compile", 4)]:
        req, states, ts = prepare_envelope(data, version)
        result = audit(data, req, version)
        require(
            result["verified"] == expected == len(ts) and result["executions"] == 0, "coverage changed"
        )
        for r in result["bindings"]:
            require(
                r["source"] == trees[r["a_id"]] and r["required"] == len(ts[r["a_id"]]["requirements"]),
                "handoff tree or check set changed",
            )
        tampered = deepcopy(req)
        tampered["requests"][0]["source"] = fr.mark("wrong")
        refuse(lambda: audit(data, tampered, version))
        tampered = deepcopy(req)
        tampered["requests"][-1]["requirements"].pop()
        refuse(lambda: audit(data, tampered, version))
        tampered = deepcopy(data)
        x = tampered["submissions"][0]
        if version == "compile":
            x["edits"][0]["fixed_code"] += "\n"
        else:
            x["histories"][0]["attempts"][0]["fixed_code"] += "\n"
        refuse(lambda: audit(tampered, req, version))
        checks.append(
            dict(
                track=version,
                submitted=expected,
                matches=result["verified"],
                measurements_required=sum(q["required"] for q in result["bindings"]),
                changed_files=sum(q["files"] for q in result["bindings"]),
                negative_checks=3,
                input_kind="maintenance_calibration" if version == "compile" else "whitespace_fixture",
                actual_method_runs=0,
                executed=0,
            )
        )
    publish(89, {"handoff.csv": table(checks)}, create)
    return checks


if __name__ == "__main__":
    os.umask(0o077)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--methods", type=Path, required=True)
    p.add_argument("--create", action="store_true")
    a = p.parse_args()
    print(verify(a.methods, a.create))
