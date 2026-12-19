"""In-memory handoff for a trusted evaluator. No execution, source export or exposure of private tests."""

import argparse
from functools import lru_cache
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fr_core as fr
import score as sc
from rw119.common import check as require, index as keyed, sha


@lru_cache(maxsize=1)
def bindings():
    current = {}
    for registry in [sc.goal_map(), *(sc.expanded_map(k) for k in sc.EXPANSIONS)]:
        require(not current.keys() & registry.keys(), "ambiguous target identity")
        current.update(registry)
    return current


def evaluation_checks(t):
    from population import SCORES
    from calibration import visibility, endpoints
    import compile_score as cs
    i = t["a_id"]
    out = []
    for req in t["requirements"]:
        if i in SCORES:
            q = cs.registry()[req["binding"]]
            require(
                (q["a_id"], q["scenario"], q["role"]) == (i, req["slot"], req["role"]), "static identity"
            )
            attrs = {k: q[k] for k in ("client", "configuration", "environment", "lock")}
        elif req["kind"] == "semantic":
            e = endpoints()[i, "old"]
            cfg = sc.local_contract(visibility()[i]["revision"])[i]
            attrs = dict(
                selector=req["binding"],
                profile=e["profile"],
                lock=e["lock"],
                environment=e["environment"],
                client=cfg["client"],
            )
            sc.semantic_match(t, attrs, b"")
        else:
            q = bindings()[req["binding"]]
            sc.target_match(t, req, q)
            attrs = {k: q[k] for k in ("client", "profile", "selector")}
        out.append(dict(**req, **attrs))
    return out


def compile_changes(i, row, state):
    import method_bridge as mb
    from population import controlled
    status, tree, digests, trial = state
    require(status == "delivered", "no received patch")
    rules = sc.read_json(controlled(mb.COMPILE_INPUT / i / "boundary.json"))["files"]
    _, before = mb.package(i, digests)
    changes = {}
    for edit in row["edits"]:
        n = mb.bind_file(i, rules, edit)
        if n not in before:
            continue
        changes[n] = mb.restore_edit(
            rules[n], before[n], edit["original_code"].encode(), edit["fixed_code"].encode()
        )
    require({n: sha(data) for n, data in changes.items()} == digests, "compiler change drift")
    return changes


def prepare_envelope(envelope, version):
    if version == "compile":
        import compile_score as cs
        req, states = cs.prepare(envelope)
        ts = cs.suite()["tasks"]
    else:
        ts = sc.suite(version)
        run, states = sc.submit(ts, envelope)
        req = sc.plan(ts, run, states)
    return req, states, keyed(ts)


def changed_cases(envelope, request, version):
    """Yield only changed files, never the original tests. The caller must treat returned bytes as untrusted."""
    if version != sc.fr7.VERSION:
        import method_bridge as mb
        from source_records import PINS
    req, states, index = prepare_envelope(envelope, version)
    require(fr.mark(request) == fr.mark(req), "request is not the exact result of prepare")
    submissions = keyed(envelope["submissions"])
    for item in req["requests"]:
        i = item["a_id"]
        t = index[i]
        if version == "compile":
            changes = compile_changes(i, submissions[i], states[i])
        else:
            resolve = sc.fr7.resolve_submission if version == sc.fr7.VERSION else mb.resolve_submission
            result, changes = resolve(t, req["run"], submissions[i]["histories"])
            require(result == states[i] and result["state"] == "delivered", "different selected output")
        if version == sc.fr7.VERSION:
            mask = sc.fr7.masks(i)
            _, _, old, raw = sc.fr7.project(mask)
        else:
            old, raw = mb.package(i, list(changes))
        require(changes and all(raw[n] != v for n, v in changes.items()), "unexpected source delivery")
        old.update({n: sha(b) for n, b in changes.items()})
        require(fr.mark(old) == item["source"], "different candidate materialization")
        route = dict(
            a_id=i,
            task=t["id"],
            trial=item["trial"],
            source=item["source"],
            archive=mask["archive"] if version == sc.fr7.VERSION else PINS[i, "old"]["archive_sha256"],
            request=fr.mark(req),
            checks=sc.fr7.checks(t) if version == sc.fr7.VERSION else evaluation_checks(t),
            changed={fr.mark(n): sha(b) for n, b in changes.items()},
        )
        yield route, changes


def audit(envelope, request, version):
    rows = []
    for entry, edits in changed_cases(envelope, request, version):
        rows.append(
            dict(
                a_id=entry["a_id"],
                trial=entry["trial"],
                source=entry["source"],
                files=len(edits),
                required=len(entry["checks"]),
                binding=fr.mark(entry),
            )
        )
    return dict(verified=len(rows), request=fr.mark(request), bindings=rows, executions=0)


if __name__ == "__main__":
    os.umask(0o077)
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--release", choices=[*sc.RELEASES, "compile"], default=sc.ACTIVE)
    a.add_argument("--submissions", type=Path, required=True)
    a.add_argument("--request", type=Path, required=True)
    a.add_argument("--out", type=Path)
    v = a.parse_args()
    inputs = [sc.read_json(sc.input_bytes(p)) for p in (v.submissions, v.request)]
    sc.save(audit(*inputs, v.release), v.out)
