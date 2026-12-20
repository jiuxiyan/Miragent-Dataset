"""Score Miragent candidate histories against independent, hash-pinned evaluator exports. Never runs code."""

import argparse
from collections import defaultdict
from functools import lru_cache
import json
import math
import os
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fr_core as fr
import fr7
from rw119.common import REPAIR, check as require, index as keyed, load, packed as encoded, sha

EMPTY = sha(b"")
RELEASE = "010d4051cb0c4ba53bee5c4dbbc5ed6cbf849ec5c1e962f64eaa066e2a74e435"
MAX = 128 * 1024**2
EXPANSIONS = {
    81: "52dafb940d3613e76e1603060d281495c4cf2b42f5abd7bd1e1d037ffd8d6bc5",
    82: "181c006787e6bc1765897217d8e210f63bb9662e23c49b0702de1a10f03012c4",
    83: "27dbc052883372ba8d202ec7a83ea3485b69012a5bb8d6e76d19019fc73f32e1",
    84: "0c1bca0feafe0b1446efbb85d47a568b90cd1c94aceacdd841e5ae3d2bbb1caa",
    88: "efd956e4512765ff551a6b1525354c63aa3363b3ad5ec193ab47273f6b94238f",
}
LEGACY_RELEASES = {
    "fr-1": (80, RELEASE),
    "fr-2": (81, "a84db7e3d349761af8cc16bd5a1d799499555aa2407ec4321d2b06b577f4ce07"),
    "fr-3": (82, "eed801d2ad2d838d88c33b0223e6438f95f4b8f64eb74a71c38d2d745f019964"),
    "fr-4": (83, "b8511fa816f3ebe14cb57fae703b9e427367903f8ed94d8098bbb1c9ec6cb422"),
    "fr-5": (85, "3da66fc90b88a3a84b800ed0e97edc8059d83590acafd9c9154b77bd1aca6485"),
    "fr-6": (88, "733ad45f56db6df1357b6f0e86bf19e3ea2c5cbb53f0a429072ff7d75f7242dc"),
}
RELEASES = {**LEGACY_RELEASES, fr7.VERSION: (137, fr7.PIN)}
ACTIVE = fr7.VERSION
GOALS = "1d5e5b943920dd0eef291f889daf3ab8a9ffe716c0db6dff4d2dc96bf4cf0faf"


@lru_cache(maxsize=1)
def goal_map():
    from population import SEALED, controlled
    raw = controlled(SEALED / "checks/initial.json")
    require(sha(raw) == GOALS, "target registry drift")
    return keyed(read_json(raw), "binding")


@lru_cache(maxsize=8)
def expanded_map(n):
    from population import SEALED, controlled
    raw = controlled(SEALED / "checks" / f"batch-{n}.json")
    require(sha(raw) == EXPANSIONS[n], "goal registry changed")
    return keyed(read_json(raw), "binding")


def target_match(t, q, meta):
    from population import get
    k = q["binding"]
    row = goal_map().get(k)
    for n in sorted(EXPANSIONS):
        if row is not None:
            break
        if t["a_id"] in {x["a_id"] for x in get(n, "contracts.json")}:
            row = expanded_map(n).get(k)
    require(
        row
        and row["task"] == t["id"]
        and row["a_id"] == t["a_id"]
        and row["slot"] == q["slot"]
        and all(row[s] == meta[s] for s in ("profile", "client", "selector")),
        "not the selected original test or configuration",
    )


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
    cutoff, pin = RELEASES[version]
    if version == fr7.VERSION:
        return allowed_suite(fr7.tasks(), pin)
    def contracts(n):
        return load(REPAIR / f"P5.{n}" / "contracts.json")

    out = contracts(77) + contracts(78)
    for n in sorted(EXPANSIONS):
        if n <= cutoff:
            out.extend(contracts(n))
    return allowed_suite(sorted(out, key=lambda t: t["a_id"]), pin)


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
    if any(t["a_id"].startswith("L-") for t in tasks):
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
            if stamp == fr7.PIN:
                bound[i] = fr7.resolve_submission(t, run, r["histories"])[0]
            else:
                import method_bridge as bridge
                bound[i] = bridge.consume(t, run, r["histories"])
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


@lru_cache(maxsize=4)
def local_contract(revision):
    from semantic import config

    return config(revision)


def semantic_match(t, meta, stdout):
    i = t["a_id"]
    from calibration import visibility, endpoints
    q = visibility()[i]
    arm = endpoints()[i, "old"]
    case = local_contract(q["revision"])[i]
    require(
        fr.mark([case, [q["old_receipt"], q["reference_receipt"]]]) == q["semantic"]
        and meta["client"] == case["client"]
        and meta["lock"] == arm["lock"]
        and meta["profile"] == arm["profile"]
        and meta["environment"] == arm["environment"],
        "not the original private check",
    )
    return sha(stdout) == case["expected"]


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
    if current:
        matched = fr7.observed(t, r, meta, stdout, part)
    elif target:
        target_match(t, r, meta)
    else:
        require(meta["selector"] == r["binding"], "unexpected semantic check")
        matched = semantic_match(t, meta, stdout)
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
    if aggregate["suite"] in {RELEASES[n][1] for n in ("fr-5", "fr-6")}:
        priors = {x["id"] for x in suite("fr-4")}
        primary = {x["id"] for x in suite("fr-5")}
        parts = {"paired": priors, "original_only": primary - priors}
        if aggregate["suite"] == RELEASES["fr-6"][1]:
            parts["archived_summary"] = {t["id"] for t in tasks} - primary
        result["by_calibration"] = {}
        for label, subset in parts.items():
            part = [t for t in tasks if t["id"] in subset]
            present = [
                (bound[t["a_id"]], observed.get(t["a_id"], [])) for t in part if t["a_id"] in bound
            ]
            state = grouped(part, fr.aggregate(part, present, run))
            result["by_calibration"][label] = {
                k: state[k]
                for k in (
                    "suite",
                    "denominator",
                    "fixed",
                    "failed",
                    "unresolved",
                    "rate",
                    "group_count",
                    "group_macro_rate",
                )
            }
    return result


def save(d, out):
    if out:
        require(out.resolve() == out and not out.exists(), "output must be a fresh absolute file path")
        with out.open("xb") as f:
            f.write(encoded(d))
    else:
        sys.stdout.buffer.write(encoded(d))


def main():
    os.umask(0o077)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("command", choices=["suite", "prepare", "score"])
    p.add_argument("--release", choices=tuple(RELEASES), default=ACTIVE)
    p.add_argument("--histories", type=Path)
    p.add_argument("--evaluator", type=Path)
    p.add_argument("--pin")
    p.add_argument("--out", type=Path)
    a = p.parse_args()
    tasks = suite(a.release)
    if a.command == "suite":
        require(not a.histories and not a.evaluator and not a.pin, "unexpected inputs")
        return save(dict(schema=fr.SCHEMA, suite=RELEASES[a.release][1], tasks=tasks), a.out)
    require(a.histories is not None, "history file required")
    records = read_json(input_bytes(a.histories))
    if a.command == "prepare":
        require(not a.evaluator and not a.pin, "unexpected evaluator")
        return save(plan(tasks, *submit(tasks, records)), a.out)
    return save(score(tasks, records, a.evaluator, a.pin), a.out)


if __name__ == "__main__":
    main()
