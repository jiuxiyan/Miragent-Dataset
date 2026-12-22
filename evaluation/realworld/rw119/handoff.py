"""In-memory handoff for a trusted evaluator. No execution, source export or exposure of private tests."""

from . import fr_core as fr, score as sc
from .common import check as require, index as keyed, sha


def prepare_envelope(envelope, version):
    ts = sc.suite(version)
    run, states = sc.submit(ts, envelope)
    return sc.plan(ts, run, states), states, keyed(ts)


def changed_cases(envelope, request, version='fr-7'):
    """Restore the selected edits in memory for the evaluator. Never run them."""
    req, states, index = prepare_envelope(envelope, version)
    require(fr.mark(request) == fr.mark(req), "request is not the exact result of prepare")
    submissions = keyed(envelope["submissions"])
    for item in req["requests"]:
        i = item["a_id"]
        t = index[i]
        result, changes = sc.fr7.resolve_submission(t, req["run"], submissions[i]["histories"])
        require(result == states[i] and result["state"] == "delivered", "different selected output")
        mask = sc.fr7.masks(i)
        _, _, old, raw = sc.fr7.project(mask)
        require(changes and all(raw[n] != v for n, v in changes.items()), "unexpected source delivery")
        old.update({n: sha(b) for n, b in changes.items()})
        require(fr.mark(old) == item["source"], "different candidate materialization")
        route = dict(
            a_id=i,
            task=t["id"],
            trial=item["trial"],
            source=item["source"],
            archive=mask["archive"],
            request=fr.mark(req),
            checks=sc.fr7.checks(t),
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
