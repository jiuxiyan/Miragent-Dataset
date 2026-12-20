"""Verify the local positive-only reference-client measurements. No programs are executed here."""

from baseline import *
from calibration import visibility, endpoints
import semantic as sem
from source_records import STORE, TASKS, archives
from collections import Counter, defaultdict
from datetime import datetime, timezone

ROOT = STORE / "feasibility"
OLD = {"A-093", "A-105"}
ALT = {"A-024", "A-026"}
SCHEDULE = {
    "positive": set(frozen(88)),
    "legacy-linked": OLD,
    "x86-ordinary": {"A-022", "A-104"},
    "x86-v3-ordinary": {"A-022"},
    "newer-ordinary": {"A-104"},
}
ENV = {
    "mac-native": (
        "11df0b3cf59f49c7fca20ab136bbd760a4e5ce257a9ec3d823bd7ec0cfa5edda",
        "bc4815a83c4cc3aa2aa8467eb1850b81a834e237b9c955e9b4bc6833488c25fd",
    ),
    "mac-compat": (
        "c69788b6e859ba34b32f337c60ddd9bebcf1e11eebca8d2aa9bdcf8b99f933b3",
        "0e3edd56f350b4f6e95dc51d247e74e9c99266aaeb9757128ca8500b06a2c464",
    ),
    "mac-dated": (
        "2252c71ac4b327df489812441e6b999d5c25f397b77f75f0ff068b10cfbe6b89",
        "0c7771a9d085cf9ae9d1f78267eff28a613347b4a0b7c55c48211630545c63f5",
    ),
    "mac-linked": (
        "b53da5b14a5f35343a094e2dee33e43049ee094dc4f59a6be776feb0d1cadbaa",
        "0c7771a9d085cf9ae9d1f78267eff28a613347b4a0b7c55c48211630545c63f5",
    ),
    "linux": (
        "11df0b3cf59f49c7fca20ab136bbd760a4e5ce257a9ec3d823bd7ec0cfa5edda",
        "d30bef5cef5de7c460f5bc6d3c1f1bd637a38dee168777f6f9a1ecbc19423f3c",
    ),
    "mac-newer": (
        "1a71dd73816f5ef73a97e094697d47d8924f43af9bb0f5dad7a806689358b297",
        "a1f936ce1a05c9957885d46dbdc5c7746159746f3a159ce3f9c74c9b7d3f12dd",
    ),
}


def lane(i, a):
    if a == "positive":
        return "mac-compat" if i in ALT else "mac-dated" if i in OLD else "mac-native"
    if a.startswith("x86"):
        return "linux"
    return "mac-linked" if a == "legacy-linked" else "mac-newer"


def raw_file(p):
    check(
        p.is_file() and ROOT in p.parents and p.resolve() == p and p.stat().st_size <= 32 * 1024**2,
        "indirect or missing file",
    )
    return p.read_bytes()


def streams(root, k, meta):
    check(set(meta) == {"code", "stdout", "stderr"} and type(meta["code"]) == int, "incomplete process")
    b = []
    for suffix in ["stdout", "stderr"]:
        raw = raw_file(root / (k + "." + suffix))
        check(sem.sha(raw) == meta[suffix], "output integrity")
        b.append(raw)
    return tuple(b)


def classify(rc, out, err, expected):
    if b"error: Undefined Behavior" in err:
        return "diagnostic_hold"
    if rc != 0:
        if b"lib.rmeta" in err and b"linking with" in err:
            return "linker"
        if b"error[E0599]" in err and b"could not compile" in err:
            return "api_not_available"
        if b"error: unsupported operation" in err:
            return "unsupported"
        if b"simd compatible cpu" in err:
            return "platform"
        raise ValueError("new nonzero result")
    check(
        not re.search(rb"(?m)^(?:fatal )?error(?:\[E\d+\])?:", err), "unexpected error on successful exit"
    )
    return "matched" if sem.sha(sem.canonical_output(out)) == expected else "different"


def check_graph(raw, i, expected):
    o = json.loads(raw)
    packages = indexed(o["packages"], "id")
    nodes = indexed(o["resolve"]["nodes"], "id")
    check(set(packages) == set(nodes), "incomplete graph")
    primary = o["resolve"]["root"]
    (dep,) = [
        packages[k] for k in nodes[primary]["dependencies"] if packages[k]["name"] == TASKS[i]["crate"]
    ]
    check(
        dep["version"] == TASKS[i]["reference_endpoint"]
        and Path(packages[primary]["manifest_path"]).parent.name == "client",
        "incorrect reference package",
    )
    actual = sem.fingerprint(
        sorted(
            (p["name"], p["version"], p.get("source") or "path", sorted(nodes[k]["features"]))
            for k, p in packages.items()
        )
    )
    check(actual == expected, "dependency change")


def inspect(i, series, spec, raw, prior):
    p = ROOT / series / i
    b = raw_file(p / "record.json")
    d = json.loads(b)
    kind = lane(i, series)
    check(
        sem.encoded(d) == b
        and d["a_id"] == i
        and d["arm"] == "reference"
        and d["kind"] == "independent_positive_only"
        and d["revision"] == visibility()[i]["revision"]
        and d["host"] == sem.HOST
        and d["previous"] == prior["receipt"] == visibility()[i]["reference_receipt"],
        "input receipt identity",
    )
    check(
        d["client"] == sem.sha(raw) == spec["client"]
        and d["expected"] == spec["expected"]
        and all(
            d[k] == prior[k]
            for k in ("graph", "client", "archive", "manifest", "lock", "source_tree", "expected")
        ),
        "input mismatch",
    )
    check((d["environment"], d["sysroot"]) == ENV[kind], "wrong environment")
    if "base_env" in d:
        check(
            d["base_env"] == prior["environment"]
            and mark([d["base_env"], d["tool_files"], d["sysroot"]]) == d["environment"],
            "tool pin mismatch",
        )
    else:
        check(prior["environment"] == d["environment"], "tool mismatch")
    check(
        d.get("target", sem.HOST) == ("x86_64-unknown-linux-gnu" if kind == "linux" else sem.HOST)
        and d.get("cpu") == ("x86-64-v3" if series == "x86-v3-ordinary" else None),
        "architecture",
    )
    dt = datetime.fromisoformat(d["clock"])
    check(
        dt.utcoffset() == timezone.utc.utcoffset(dt) and dt.date().isoformat() == "2026-12-16",
        "measurement date",
    )
    logs = d["logs"]
    m, _ = streams(p, "metadata", logs["metadata"])
    check(logs["metadata"]["code"] == 0, "missing build metadata")
    check_graph(m, i, d["graph"])
    check(
        set(logs) == set(d["status"]) | {"metadata"}
        and "dev" in d["status"]
        and set(d["status"]) <= {"dev", "release"},
        "unknown stages",
    )
    check(
        {v.name for v in p.iterdir()}
        == {"record.json"} | {k + "." + stream for k in logs for stream in ("stdout", "stderr")},
        "unexpected stored file",
    )
    outcomes = {}
    for k in ("dev", "release"):
        if k not in logs:
            continue
        o, e = streams(p, k, logs[k])
        c = logs[k]["code"]
        state = classify(c, o, e, d["expected"])
        if state == "different":
            # The approved client prints cfg!(debug_assertions). Keep this as a separate outcome.
            dev = raw_file(p / "dev.stdout")
            check(
                i == "A-117"
                and k == "release"
                and dev.count(b"true") == 1
                and dev.replace(b"true", b"false") == o
                and raw.count(b"cfg!(debug_assertions)") == 1
                and any(
                    b"println!" in line
                    and b"cfg!(debug_assertions)" in line
                    and dev.strip().replace(b"true", b"{}") in line
                    for line in raw.splitlines()
                ),
                "unexpected output mismatch",
            )
            state = "profile_flag"
        flag = (
            "nonzero"
            if c
            else (
                "diagnostic"
                if b"error:" in e or b"error[" in e
                else "match" if state == "matched" else "different"
            )
        )
        check(flag == d["status"][k], "stale preliminary classification")
        outcomes[k] = state
    check(("release" in outcomes) == (outcomes["dev"] != "diagnostic_hold"), "planned stops")
    return dict(
        a_id=i,
        series=series,
        environment=kind,
        clock=d["clock"],
        dev=outcomes["dev"],
        release=outcomes.get("release", "stopped"),
        input_prior=prior["receipt"],
        receipt=sem.sha(b),
    )


def decide(records):
    check(records and records[0]["series"] == "positive", "absent primary observation")
    check(
        len({r["a_id"] for r in records}) == 1 and len({r["receipt"] for r in records}) == len(records),
        "mixed records",
    )
    if any("diagnostic_hold" in (r["dev"], r["release"]) for r in records):
        check(
            records[-1]["dev"] == "diagnostic_hold" and records[-1]["release"] == "stopped",
            "post-diagnostic measurement",
        )
        return "diagnostic_hold"
    final = records[-1]
    if len(records) > 1:
        check(all(r["dev"] == r["release"] == "linker" for r in records[:-1]), "non-linker retry")
    check(final["dev"] == "matched" and final["release"] in ("matched", "profile_flag"), "not a pair")
    return final["release"]


def build():
    rows = []
    results = []
    check(
        set(ROOT.glob("*/A-*/record.json"))
        == {ROOT / a / i / "record.json" for a, ids in SCHEDULE.items() for i in ids},
        "receipt set differs",
    )
    t = frozen(88)
    paired = frozen(83)
    for i in sorted(t):
        rev = visibility()[i]["revision"]
        c = sem.config(rev)[i]
        raw = sem.source(i, rev, c)
        sem.legal(i, raw)
        old = sem.verify_arm(i, "reference", rev, c)
        check(
            old["outcome"] == "match" and old["source_tree"] == t[i]["reference"], "wrong original receipt"
        )
        series = sorted(
            [inspect(i, a, c, raw, old) for a, ids in SCHEDULE.items() if i in ids],
            key=lambda r: r["clock"],
        )
        rows.extend(series)
        results.append(
            dict(
                a_id=i,
                paired=i in paired,
                observations=sum(1 + int(r["release"] != "stopped") for r in series),
                result=decide(series),
                final_environment=series[-1]["environment"],
                evidence=mark(series),
            )
        )
    check(len({r["receipt"] for r in rows}) == len(rows), "duplicate measurements")
    counts = dict(
        cases=len(results),
        sessions=len(rows),
        observations=sum(r["observations"] for r in results),
        states=dict(Counter(r[k] for r in rows for k in ("dev", "release") if r[k] != "stopped")),
        by_task=dict(Counter(q["result"] for q in results)),
        paired_only=dict(Counter(q["result"] for q in results if q["paired"])),
        old_targets_rerun=0,
        reference_targets_rerun=0,
        method_runs=0,
    )
    return rows, results, counts


if __name__ == "__main__":
    a = settings()
    obs, results, counts = build()
    publish(
        {"P5.94/measurements.csv": obs, "P5.94/ordinary.csv": results, "P5.94/summary.json": counts},
        a.create,
    )
    print(counts)
