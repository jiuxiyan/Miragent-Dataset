"""Score Miragent candidate histories against independent, hash-pinned evaluator exports. Never runs code."""

from collections import defaultdict
import json
import math
import re
import sys

from . import fr_core as fr, fr7
from .common import check as require, index as keyed, packed as encoded, sha

EMPTY = sha(b"")
MAX = 128 * 1024**2
ACTIVE = fr7.VERSION


def unique_pairs(pairs):
    d = dict(pairs)
    require(len(d) == len(pairs), "duplicate JSON key")
    return d


def invalid(_):
    raise ValueError("non-finite JSON number")


def read_json(b):
    require(0 < len(b) <= MAX, "bad JSON size")
    return json.loads(b, object_pairs_hook=unique_pairs, parse_constant=invalid)


def input_bytes(p):
    require(
        p.is_absolute() and p.resolve() == p and p.is_file() and p.stat().st_size <= MAX,
        "invalid evidence location",
    )
    return p.read_bytes()


def allowed_suite(tasks, pin):
    for t in tasks:
        fr.validate(t)
    require(
        tasks and len(keyed(tasks)) == len(tasks) and fr.mark(sorted(t["id"] for t in tasks)) == pin,
        "changed suite",
    )
    return tasks


def suite(version=ACTIVE):
    require(version == ACTIVE, 'expected fr-7')
    return allowed_suite(fr7.tasks(), fr7.PIN)


def submit(tasks, histories):
    fr.fields(histories, "schema suite run submissions")
    stamp = fr.mark(sorted(t["id"] for t in tasks))
    require(
        histories["schema"] == fr.SCHEMA
        and stamp == histories["suite"]
        and fr.valid(histories["run"])
        and type(histories["submissions"]) is list,
        "history envelope",
    )
    require(stamp == fr7.PIN and all(fr7.known(t) for t in tasks), "incomplete or altered fr-7 suite")
    run = histories["run"]
    cases = keyed(tasks)
    rows = keyed(histories["submissions"])
    require(set(rows) <= set(cases), "out-of-scope result")
    bound = {}
    for i, r in rows.items():
        t = cases[i]
        if "histories" in r:
            fr.fields(r, "a_id histories")
            bound[i] = fr7.resolve_submission(t, run, r["histories"])[0]
        else:
            fr.fields(r, "a_id state method_receipt")
            require(
                r["state"] in {"method_timeout", "no_patch"} and fr.valid(r["method_receipt"]),
                "unreported method output",
            )
            bound[i] = fr.trial(t, "method", run, None, r["method_receipt"], r["state"])
    return run, bound


def plan(tasks, run, submitted):
    index = keyed(tasks)
    requests = []
    for i, v in sorted(submitted.items()):
        t = index[i]
        if v["state"] != "delivered":
            continue
        requests.append(
            dict(a_id=i, task=t["id"], source=v["source"], trial=v["id"], requirements=t["requirements"])
        )
    return dict(
        schema=fr.SCHEMA,
        suite=fr.mark(sorted(t["id"] for t in tasks)),
        run=run,
        requests=requests,
        pending=sorted(set(index) - set(submitted)),
        method_failures=sorted(i for i, v in submitted.items() if v["state"] != "delivered"),
    )


def grouped(tasks, report):
    if report["rate"] is None:
        require(len(report["unresolved"]) > 0, "missing overall score")
    groups = defaultdict(list)
    index = keyed(report["results"])
    for t in tasks:
        groups[t["group"]].append(index.get(t["a_id"], {}).get("credit"))
    group_stats = []
    for name, values in sorted(groups.items()):
        done = None not in values
        group_stats.append(
            dict(
                group=name,
                count=len(values),
                fixed=sum(v is True for v in values),
                rate=values.count(True) / len(values) if done else None,
            )
        )
    return dict(
        report,
        group_count=len(groups),
        group_macro_rate=(
            math.fsum(q["rate"] for q in group_stats) / len(groups)
            if report["rate"] is not None
            else None
        ),
        groups=group_stats,
    )


def raw_stream(storage, h):
    require(h == EMPTY or fr.valid(h), "invalid stream digest")
    raw = b"" if h == EMPTY else input_bytes(storage / "objects" / h)
    require(sha(raw) == h, "altered stream")
    return raw


def evidence_status(t, r, storage, current=False, part=None):
    """The tested tree and opened test must be recorded by the evaluator, never by the submitted method."""
    meta = r["measurement"]
    if meta.get("state") in fr.UNRESOLVED:
        fr.fields(meta, "state report")
        require(fr.valid(meta["report"]), "no failure record")
        raw_stream(storage, meta["report"])
        return meta["state"]
    legacy = current and t["a_id"].startswith("L-")
    if legacy and r["slot"] == "heldout" and part is None:
        return fr7.semantic_result(t, r, lambda t, x, p: evidence_status(t, x, storage, True, p))
    fr.fields(
        meta,
        "state stage engine checks_intact compiled_tree after_tree check_binding code stdout stderr "
        "profile environment client lock postcondition selector" + (" recipe" if legacy else ""),
    )
    target = r["slot"] != "heldout"
    require(
        meta["state"] == "observed"
        and meta["stage"] in ("build", "run")
        and meta["engine"] == ("miri" if target else "semantic")
        and meta["checks_intact"] is True
        and fr.valid(r["source"])
        and meta["compiled_tree"] == r["source"] == meta["after_tree"]
        and meta["check_binding"] == r["binding"]
        and all(fr.valid(meta[k]) for k in ("environment", "client", "lock"))
        and type(meta["profile"]) is str
        and type(meta["postcondition"]) is bool
        and type(meta["code"]) is int,
        "unverified measurement",
    )
    stdout = raw_stream(storage, meta["stdout"])
    stderr = raw_stream(storage, meta["stderr"])
    log = stderr + b"\n" + stdout
    code = meta["code"]
    require(0 <= code <= 255, "invalid process status")
    require(current, "expected fr-7 measurements")
    matched = fr7.observed(t, r, meta, stdout, part)
    if re.search(
        rb"(?i)unsupported operation|timed out|could not execute process|could not find .+ in registry|"
        rb"failed to download|failed to get .+ as a dependency|no space left on device|internal compiler error",
        log,
    ):
        return "invalid_measurement"
    if meta["stage"] == "build":
        require(code != 0 and not meta["postcondition"], "inconsistent build")
        return (
            "build_rejected"
            if re.search(rb"(?m)^error(?:\[[^\]]+\])?:", stderr)
            else "invalid_measurement"
        )
    ub = b"error: Undefined Behavior" in log
    if ub:
        return "miri_error" if target else "wrong_result"
    if target:
        if not re.search(rb"(?i)cargo-miri runner|miri[_-]runner|\brunning [^\n]{0,240}miri", stderr) and not (
            legacy and fr7.old_runner(t, meta, stderr)
        ):
            return "invalid_measurement"
        if re.search(rb"(?m)^test result: ok\. 0 passed;", stdout) and not re.search(
            rb"(?m)^test result: ok\. [1-9][0-9]* passed;", stdout
        ):
            return "invalid_measurement"
    if code != 0:
        return "program_abort"
    if re.search(rb"(?m)^error(?:\[[^\]]+\])?:|test result: FAILED", log):
        return "invalid_measurement"
    if current and target and not matched:
        return "invalid_measurement"
    if not target and not matched:
        return "behavior_changed"
    if not meta["postcondition"]:
        return "wrong_result"
    return "pass"


def ingest(tasks, prepared, submitted, storage, pin):
    require(
        storage.resolve() == storage and storage.is_dir() and fr.valid(pin),
        "untrusted evaluator location",
    )
    raw = input_bytes(storage / "manifest.json")
    require(sha(raw) == pin, "trusted archive pin mismatch")
    doc = read_json(raw)
    fr.fields(doc, "schema suite run request observations")
    require(
        (doc["schema"], doc["suite"], doc["run"], doc["request"])
        == (fr.SCHEMA, prepared["suite"], prepared["run"], fr.mark(prepared))
        and type(doc["observations"]) is list,
        "unrelated request",
    )
    index = keyed(tasks)
    records = defaultdict(list)
    seen = set()
    for r in doc["observations"]:
        fr.fields(r, "a_id task trial source slot binding measurement")
        i = r["a_id"]
        require(
            i in submitted and i in index and submitted[i]["state"] == "delivered", "unrequested test"
        )
        t = index[i]
        v = submitted[i]
        required = fr.validate(t)
        slot = r["slot"]
        require(
            (i, slot) not in seen
            and slot in required
            and (r["task"], r["trial"], r["source"], r["binding"])
            == (t["id"], v["id"], v["source"], required[slot]["binding"]),
            "wrong trial, source or check",
        )
        seen.add((i, slot))
        verdict = evidence_status(t, r, storage, prepared["suite"] == fr7.PIN)
        records[i].append(fr.observation(t, v, required[slot], verdict, fr.mark(r)))
    return records


def score(tasks, histories, storage=None, pin=None):
    run, bound = submit(tasks, histories)
    request = plan(tasks, run, bound)
    require(
        (storage is None) == (pin is None),
        "evaluator output and its external digest must be provided together",
    )
    observed = ingest(tasks, request, bound, storage, pin) if storage is not None else {}
    aggregate = fr.aggregate(tasks, [(v, observed.get(i, [])) for i, v in bound.items()], run)
    result = grouped(tasks, aggregate)
    if aggregate["suite"] == fr7.PIN:
        result["by_source"] = {}
        for prefix in ("A", "L"):
            part = [t for t in tasks if t["a_id"].startswith(prefix + "-")]
            present = [(bound[t["a_id"]], observed.get(t["a_id"], []))
                       for t in part if t["a_id"] in bound]
            state = grouped(part, fr.aggregate(part, present, run))
            result["by_source"][prefix] = {k: state[k] for k in
                ("denominator", "fixed", "failed", "unresolved", "rate", "group_count", "group_macro_rate")}
    return result


def save(d, out):
    if out:
        require(out.resolve() == out and not out.exists(), "output must be a fresh absolute file path")
        with out.open("xb") as f:
            f.write(encoded(d))
    else:
        sys.stdout.buffer.write(encoded(d))
