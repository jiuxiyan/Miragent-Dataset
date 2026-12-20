"""Recompute the maintenance ledger from pinned local records. No client or build is started."""

import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
EX = ROOT.parent
sys.path.insert(0, str(EX / "repair"))
from population import STORE, sha, fingerprint, require, original_bytes, serialize, TASKS
from source_records import archives
from projects import extract
from calibration import visibility
import semantic as sem

PRIVATE = STORE / "reference-fixes"
SPECS = "1b6acec5836f8edca6ec071d5b0aac522ff0926591c743fb75d24c892e45de73"
RECORDS = "90c6348c99075f89ecea787bbb76b857edf166bf04cc8a8938a05b51305e8b69"
HISTORICAL = "cd46881249dc97e42d555dd61e408ce680562c1559e022ae11d446a616475c6b"
RESULT = ROOT / "P5.101" / "checks.jsonl"


def read(p, expected=None):
    b = original_bytes(p)
    if expected:
        require(sha(b) == expected, "pin " + p.name)
    return b


def file_map(path):
    return {p.relative_to(path).as_posix(): sha(read(p)) for p in path.rglob("*") if p.is_file()}


def verify_patch(i, row):
    root = PRIVATE / "patches"
    m = json.loads(read(root / (i + ".json")))
    patch = read(root / (i + ".patch"), m["patch"])
    require(
        m["a_id"] == i
        and m["crate"] == row["package"]
        and m["base"] == row["original_version"]
        and m["consulted"] == row["reference_version"]
        and m["consulted_tree"] == row["reference_tree"]
        and m["archive"] == row["original_archive"]
        and m["before"] == row["original_tree"],
        "endpoint mismatch",
    )
    side, p, h = archives(TASKS[i])[0]
    require(side == "old" and h == m["archive"], "wrong release")
    with tempfile.TemporaryDirectory() as temp:
        dest = Path(temp).resolve() / "subject"
        before = extract(p, h, dest)
        require(fingerprint(before) == m["before"] and file_map(dest) == before, "base tree")
        files = m["files"]
        for f, info in files.items():
            require(
                re.fullmatch(r"src/[\w./-]+\.rs", f)
                and f in before
                and not set(f.split("/")) & {".", "..", "tests", "test", ""}
                and info["before"] == before[f],
                "file scope",
            )
        for args in [["--check"], []]:
            subprocess.run(
                ["git", "apply", "--whitespace=error-all", *args, "-"],
                cwd=dest,
                input=patch,
                check=True,
                env={"PATH": os.environ["PATH"], "HOME": temp, "GIT_CONFIG_NOSYSTEM": "1"},
            )
        after = file_map(dest)
        require(
            before.keys() == after.keys()
            and {k: after[k] for k in after if after[k] != before[k]}
            == {k: v["after"] for k, v in files.items()}
            and fingerprint(after) == m["after"],
            "patched tree",
        )
        info = subprocess.run(
            ["git", "apply", "--numstat", "-"], cwd=dest, input=patch, capture_output=True, check=True
        ).stdout.decode()
        require(
            {f: (int(a), int(b)) for a, b, f in (r.split("\t") for r in info.splitlines())}
            == {k: (v["plus"], v["minus"]) for k, v in files.items()},
            "line count",
        )
    return m


def record(path, pin):
    f = PRIVATE / path
    t = json.loads(read(f, pin))
    folder = f.parent
    i = t["a_id"]
    require(
        folder.name == i and folder.parent.name == t["series"] and f.name == "outcome.json", "path drift"
    )
    for key in ("manifest", "lock"):
        read(folder / ("Cargo.toml" if key == "manifest" else "Cargo.lock"), t[key])
    for name, log in t["logs"].items():
        for stream in ("stdout", "stderr"):
            b = read(folder / (name + "." + stream), log[stream])
            if stream == "stdout" and "canonical" in log:
                require(sha(sem.canonical_output(b)) == log["canonical"], "output mapping")
    require(t["logs"]["metadata"]["code"] == 0, "missing metadata")
    meta = json.loads(read(folder / "metadata.stdout"))
    root = meta["resolve"]["root"]
    (parent,) = [p for p in meta["packages"] if p["id"] == root]
    depids = next(n["dependencies"] for n in meta["resolve"]["nodes"] if n["id"] == root)
    (target,) = [p for p in meta["packages"] if p["name"] == TASKS[i]["crate"] and p["id"] in depids]
    require(
        target["version"] == TASKS[i]["version"]
        and not target["source"]
        and Path(target["manifest_path"])
        == Path(parent["manifest_path"]).parents[1] / "subject" / "Cargo.toml",
        "wrong build subject",
    )
    if t["ordinary"] == "focused":
        raw = read(folder / "normal.rs", t["client"])
        sem.legal(i, raw)
    if t["ordinary"] == "independent" and t["series"] != "ninth":
        sem.legal(i, read(PRIVATE / "controls" / i / "normal.rs", t["client"]))
    for test in t.get("types", []):
        key = test["name"]
        raw = read(PRIVATE / "controls" / i / (key + ".rs"), test["source"])
        require(
            raw.startswith(b"#![forbid(unsafe_code)]")
            and b"unsafe " not in raw
            and sha(raw) not in sem.entry_hashes(),
            "type input",
        )
        errors = [
            x["message"]
            for x in map(json.loads, read(folder / (key + ".stdout")).splitlines())
            if x["reason"] == "compiler-message" and x["message"]["level"] == "error"
        ]
        observed = [(e.get("code") or {}).get("code") for e in errors]
        want = test["expected"]
        require(
            test["ok"] is True
            and observed == test["observed"]
            and t["logs"][key]["code"] == (0 if want is None else 101)
            and (
                (want is None and not observed)
                or (
                    want == "E0277"
                    and set(observed) == {want}
                    and all(
                        any(
                            span["is_primary"] and span["file_name"] == "src/main.rs" for span in e["spans"]
                        )
                        for e in errors
                    )
                )
            ),
            "wrong type result",
        )
    diag = any(b"error: Undefined Behavior" in read(folder / (step + ".stderr")) for step in t["logs"])
    if "native" in t:
        require(
            (t["native"] == "match")
            == (
                t["logs"]["check"]["code"] == 0
                and t["logs"].get("run", {}).get("code") == 0
                and t["logs"]["run"]["stdout"] == t["expected"]
            ),
            "native outcome",
        )
    if t["miri"] == "match":
        keys = ["miri"] if "native" in t else ["dev", "release"]
        require(
            not diag
            and all(t["logs"][k]["code"] == 0 and t["logs"][k]["canonical"] == t["expected"] for k in keys),
            "interpreter outcome",
        )
    if t["series"] in ("dated1", "dated2", "linux", "linux_v3"):
        require(
            t["environment"] == fingerprint([t["tools"], t["sysroot"], t["target"], t["cpu"]])
            and t["graph"] == t["host_graph"],
            "unbound alternate environment",
        )
    return dict(t, receipt=pin, diagnostic=diag)


def rebuild():
    source = read(EX / "feasibility/P5.95/cases.jsonl", HISTORICAL)
    rows = {r["a_id"]: r for r in map(json.loads, source.splitlines()) if not r["recommended"]}
    require(len(rows) == 37 and fingerprint(file_map(PRIVATE / "patches")) == SPECS, "patch inventory")
    ledger = json.loads(read(PRIVATE / "receipt-index.json", RECORDS))
    require(
        len(ledger) == 112
        and set(ledger) == {f.relative_to(PRIVATE).as_posix() for f in PRIVATE.glob("*/*/*/outcome.json")},
        "receipt inventory",
    )
    checks = {}
    for path, pin in ledger.items():
        t = record(path, pin)
        key = (t["series"], t["a_id"])
        require(key not in checks and key[1] in rows, "duplicate")
        checks[key] = t
    require(
        {k for k, v in checks.items() if v["diagnostic"]}
        == {
            ("direct", "A-020"),
            ("ninth", "A-050"),
            ("ninth", "A-108"),
            ("linux_v3", "A-022"),
            ("dated2", "A-093"),
        },
        "diagnostic inventory",
    )
    output = []
    versions = visibility()
    for i, v in sorted(rows.items()):
        spec = verify_patch(i, v)
        series = {k: x for (k, j), x in checks.items() if j == i}
        for t in series.values():
            require(t["archive"] == spec["archive"], "archive mismatch")
        active = {k: x for k, x in series.items() if x["patch"] == spec["patch"]}
        require(all(x["source_tree"] == spec["after"] for x in active.values()), "patch tree mismatch")
        (dev,) = [
            x
            for k, x in active.items()
            if k
            in {
                "first",
                "second",
                "third",
                "fourth",
                "fifth",
                "sixth",
                "seventh",
                "eighth",
                "tenth",
                "dev2",
            }
        ]
        rel = active["release2" if i == "A-020" else "release"]
        require(
            rel["profile"] == "release"
            and all(
                dev[k] == rel[k]
                for k in [
                    "client",
                    "lock",
                    "graph",
                    "environment",
                    "manifest",
                    "expected",
                    "baseline",
                    "native",
                    "miri",
                    "types",
                    "ordinary",
                ]
            ),
            "profile drift",
        )
        r = versions[i]["revision"]
        contract = sem.config(r)[i]
        ref = sem.verify_arm(i, "old", r, contract)
        require(
            dev["baseline"] == ref["receipt"]
            and ref["graph"] == dev["graph"]
            and ref["environment"] == dev["environment"]
            and (i == "A-072" or (dev["manifest"] == ref["manifest"] and dev["lock"] == ref["lock"])),
            "normal contract",
        )
        require(
            dev["native"] == "match"
            and dev["ordinary"]
            == ("independent" if v["reference_ordinary"] == "diagnostic_hold" else "frozen"),
            "ordinary client class",
        )
        if dev["ordinary"] == "frozen":
            require(
                dev["client"] == ref["client"]
                and dev["expected"] == ref["expected"]
                and dev["client"] == sha(sem.source(i, r, contract)),
                "frozen control identity",
            )
        else:
            require(dev["client"] != ref["client"] and dev["expected"] == sha(b""), "ordinary isolation")
        bindings = {}
        for k, x in active.items():
            if "native_record" in x:
                original = dev if k == "dated1" else active["direct"]
                require(
                    original["receipt"] == x["native_record"]
                    and all(
                        x[key] == original[key]
                        for key in ("client", "graph", "expected", "lock", "manifest")
                    ),
                    "cross-target mismatch",
                )
                bindings[k] = x["receipt"]
        if i == "A-093":
            require(dev["miri"] == "not_run" and active["dated1"]["miri"] == "match", "historic Miri")
        else:
            require(dev["miri"] == "match", "primary Miri")
        focus = active.get("direct2") or active.get("direct")
        extra = "none"
        if focus:
            require(
                focus["native"] == "match"
                and focus["client"] != dev["client"]
                and focus["extra_features"] == (["compact_arena/uninit"] if i == "A-008" else []),
                "focused trial",
            )
            if i in {"A-022", "A-093"}:
                require(active["linux_v3" if i == "A-022" else "dated2"]["diagnostic"], "expected hold")
                extra = "diagnostic_hold"
            elif i == "A-065":
                require(active["linux"]["miri"] == "match", "tls alternative")
                extra = "matched_linux"
            else:
                require(focus["miri"] == "match", "focused Miri")
                extra = "matched"
        output.append(
            dict(
                a_id=i,
                origin=spec["origin"],
                archive=spec["archive"],
                result_tree=spec["after"],
                patch=spec["patch"],
                spec=sha(read(PRIVATE / "patches" / (i + ".json"))),
                files=len(spec["files"]),
                added=sum(f["plus"] for f in spec["files"].values()),
                removed=sum(f["minus"] for f in spec["files"].values()),
                client=dev["client"],
                ordinary=dev["ordinary"],
                native_profiles=2,
                miri_profiles=2,
                miri_env="legacy" if i == "A-093" else "standard",
                dev=dev["receipt"],
                release=rel["receipt"],
                extra=extra,
                additional=focus["receipt"] if focus else None,
                additional_native=bool(focus),
                extra_features=focus["extra_features"] if focus else [],
                types_allowed=sum(z["expected"] is None for z in dev["types"]),
                types_rejected=sum(z["expected"] is not None for z in dev["types"]),
                other_runs=bindings,
                attempts={k: x["receipt"] for k, x in series.items()},
                superseded=sorted({t["patch"] for t in series.values()} - {spec["patch"]}),
                old_target_runs=0,
                repair_target_runs=0,
            )
        )
    return serialize(output)


if __name__ == "__main__":
    require(len(sys.argv) == 1, "read-only audit")
    result = rebuild()
    require(result == read(RESULT), "ledger changed")
    print("Verified 37 maintenance patches, 112 records and all stored output digests.")
