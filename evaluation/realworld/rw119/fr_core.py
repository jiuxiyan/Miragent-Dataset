"""Self-contained adjudication of evidence supplied by a trusted evaluator, independent of the method."""

import hashlib, json, re
from collections import Counter

SCHEMA = "miragent-fr-v1"
BAD_TARGET = {"miri_error", "build_rejected", "wrong_result", "program_abort"}
BAD_SEMANTIC = {"behavior_changed", "build_rejected", "wrong_result", "program_abort"}
UNRESOLVED = {"not_run", "infra_error", "evaluator_timeout", "invalid_measurement", "unresolved"}
NO_RESULT = {"no_patch", "unchanged", "method_timeout", "invalid_edit"}


def check(v, reason):
    if not v:
        raise ValueError(reason)


def digest(b):
    return hashlib.sha256(b).hexdigest()


def mark(v):
    return digest(
        json.dumps(v, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode()
    )


def valid(h):
    return type(h) is str and bool(re.fullmatch("[a-f0-9]{64}", h)) and h not in (digest(b""), "0" * 64)


def fields(x, keys):
    check(type(x) is dict and set(x) == set(keys.split()), "incorrect or extra fields")


def seal(x):
    return dict(**x, id=mark(x))


def sealed(x):
    check("id" in x and x["id"] == mark({k: v for k, v in x.items() if k != "id"}), "seal mismatch")


def validate(t):
    fields(t, "schema id a_id group old reference input requirements")
    sealed(t)
    legacy = isinstance(t["a_id"], str) and t["a_id"].startswith("L-")
    if legacy:
        from . import fr7
        check(fr7.known(t), "unregistered legacy task")
    check(
        t["schema"] == SCHEMA
        and (legacy or re.fullmatch(r"A-(?:00[1-9]|0[1-9]\d|1[01]\d|120)", t["a_id"]))
        and t["group"]
        and all(valid(t[k]) for k in ("old", "reference", "input"))
        and t["old"] != t["reference"],
        "task identity",
    )
    req = t["requirements"]
    check(type(req) is list and len(req) > 1, "missing metric component")
    for q in req:
        fields(q, "slot kind binding")
        check(
            q["kind"] in ("target", "semantic")
            and valid(q["binding"])
            and type(q["slot"]) is str
            and re.fullmatch("[a-zA-Z0-9._/@-]{1,148}" if legacy else "[a-zA-Z0-9._/-]{1,148}", q["slot"]),
            "invalid requirement",
        )
    check(
        {q["kind"] for q in req} == {"target", "semantic"}
        and len({q["slot"] for q in req}) == len({q["binding"] for q in req}) == len(req),
        "duplicate or incomplete task",
    )
    return {q["slot"]: q for q in req}


def trial(t, role, run, source, selection, state="delivered"):
    validate(t)
    check(
        role in ("original", "reference", "maintenance", "method") and valid(run) and valid(selection),
        "invalid evaluation",
    )
    if role == "method":
        check(
            state in NO_RESULT | {"delivered"}
            and (valid(source) and source != t["old"] if state == "delivered" else source is None),
            "invalid patch",
        )
    elif role == "maintenance":
        check(
            state == "delivered" and valid(source) and source not in (t["reference"], t["old"]),
            "invalid control",
        )
    else:
        check(
            state == "delivered" and source == t["old" if role == "original" else "reference"],
            "not a calibration arm",
        )
    return seal(dict(task=t["id"], role=role, run=run, source=source, selection=selection, state=state))


def observation(t, v, req, verdict, proof):
    return dict(
        task=t["id"],
        trial=v["id"],
        source=v["source"],
        binding=req["binding"],
        slot=req["slot"],
        verdict=verdict,
        evidence=proof,
    )


def decide(t, v, rows):
    requirements = validate(t)
    fields(v, "id task role run source selection state")
    check(
        v == trial(t, v["role"], v["run"], v["source"], v["selection"], v["state"]), "unbound candidate"
    )
    check(type(rows) is list, "missing observations")
    evidence = set()
    seen = {}
    failed = set()
    pending = set()
    for r in rows:
        fields(r, "task trial source binding slot verdict evidence")
        slot = r["slot"]
        check(
            slot in requirements
            and slot not in seen
            and valid(r["evidence"])
            and r["evidence"] not in evidence,
            "extra, duplicate or unproven result",
        )
        q = requirements[slot]
        check(
            r == observation(t, v, q, r["verdict"], r["evidence"]),
            "result belongs to a different candidate or requirement",
        )
        allowed = BAD_TARGET if q["kind"] == "target" else BAD_SEMANTIC
        verdict = r["verdict"]
        check(verdict in allowed | UNRESOLVED | {"pass"}, "unknown outcome")
        evidence.add(r["evidence"])
        seen[slot] = verdict
        if verdict in allowed:
            failed.add(q["kind"])
        if verdict in UNRESOLVED:
            pending.add(slot)
    missing = set(requirements) - set(seen)
    if v["state"] in NO_RESULT:
        check(not rows, "unexpected results without a patch")
        outcome = v["state"]
        credit = False
        missing = set()
    elif missing or pending:
        outcome = "unresolved"
        credit = None
    elif failed:
        outcome = "failed_" + ("_and_".join(sorted(failed)))
        credit = False
    else:
        outcome = "pass"
        credit = True
    return dict(
        a_id=t["a_id"],
        trial=v["id"],
        role=v["role"],
        outcome=outcome,
        credit=credit,
        required=len(requirements),
        received=len(seen),
        missing=sorted(missing),
        unresolved=sorted(pending),
        evidence=mark(sorted(rows, key=lambda x: x["slot"])),
    )


def aggregate(tasks, trials, run):
    check(
        valid(run) and len(tasks) == len({t["id"] for t in tasks}) == len({t["a_id"] for t in tasks}) > 0,
        "empty or duplicate population",
    )
    for t in tasks:
        validate(t)
    by = {t["id"]: t for t in tasks}
    results = {}
    used = set()
    for v, rows in trials:
        key = v["task"]
        check(
            v["role"] == "method" and v["run"] == run and key in by and key not in results,
            "wrong method trial",
        )
        r = decide(by[key], v, rows)
        for q in rows:
            check(q["evidence"] not in used, "cross-task reuse")
            used.add(q["evidence"])
        results[key] = r
    missing = sorted(by[k]["a_id"] for k in set(by) - set(results))
    unresolved = sorted([r["a_id"] for r in results.values() if r["credit"] is None] + missing)
    successes = sum(r["credit"] is True for r in results.values())
    failures = sum(r["credit"] is False for r in results.values())
    n = len(tasks)
    return dict(
        schema=SCHEMA,
        run=run,
        suite=mark(sorted(by)),
        denominator=n,
        fixed=successes,
        failed=failures,
        missing=missing,
        unresolved=unresolved,
        rate=successes / n if not unresolved else None,
        outcomes=dict(Counter(r["outcome"] for r in results.values())),
        results=[results[k] for k in sorted(results, key=lambda k: by[k]["a_id"])],
    )
