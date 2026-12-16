"""Validate a previously supplied maintenance edit and run only the isolated legal client on that exact tree."""

from defined_scope import *
from source_records import PINS
from calibration import visibility
import method_bridge as bridge
import semantic as sem
import tempfile

CASE = "A-045"
PATCH = "83f7ac2e4f8cc4669846e4e1cae7e5bb31d5cc03210f7a5d388f2a1a6154a4fd"
FIXED = "a8ef351073c938387b119c911275462d78b23e5513319fd1cff7a34b068739e2"
DEST = SEALED / "maintenance" / CASE
VERIFIED = {
    CASE: (FIXED, PATCH),
    "A-035": (
        "da5c6d03fc8cd83597953e8960bd664bd78dce2cda4015821472f47c08d55ab6",
        "a3e384d45a5b3267f7f708df41a1566ca3eb78ed5c8ce197093cbe033f53e4f6",
    ),
    "A-100": (
        "6edb6f9e149323c2a2d50635f357414060a8bf6bb427a633eee420e834f8444f",
        "b3dbf6e309def58e7f60671b50adeaacd9f6230392011dd2d59429960dc31e05",
    ),
}


def records():
    i = CASE
    t = TASKS[i]
    (client,) = entries(i)
    require(b"catch_unwind" in blob(client), "wrong evaluation contract")
    subject = {t["source_sha256"]: "old", t["reference_sha256"]: "reference"}
    complete = {}
    rows = {}
    success = set()
    with archive(53) as z:
        loc = by_hash(z)
        for n in z.index:
            if not n.endswith(".json") or z.getinfo(n).file_size > 500000:
                continue
            raw = read(z, n)
            if b"miri_exit_code" not in raw:
                continue
            q = json.loads(raw)
            if not isinstance(q, dict) or q.get("source_archive_sha256") not in subject:
                continue
            side = endpoint(i, q)
            base = subject[q["source_archive_sha256"]]
            require(
                (base == side or base == "old" and side == "overlay")
                and all(
                    q[k] is True
                    for k in (
                        "inputs_unchanged",
                        "completed",
                        "package_source_unchanged_after_overlay",
                        "toolchain_unchanged",
                    )
                )
                and client in q["input_sha256"].values()
                and not q["actual_Miragent_consumer_tested"],
                "unrecognized evidence",
            )
            version = "TB" if "tree-borrows" in str(q["effective_miriflags"]) else "SB"
            before = q["pristine_source_files_sha256"]
            after = q["post_overlay_source_files_sha256"]
            require(
                fingerprint(before) == PINS[i, base]["source_tree"]
                and set(before) == set(after)
                and fingerprint(after) == (FIXED if side == "overlay" else PINS[i, base]["source_tree"]),
                "different program tree",
            )
            if side == "overlay":
                require(PATCH in q["evaluation_overlay_sha256"].values(), "unverified maintenance patch")
                require(not complete or complete == after, "inconsistent maintained tree")
                complete = after
            steps = q["steps"]
            require(
                len(steps) == (5 if side == "overlay" else 3)
                and all(not p["timed_out"] for p in steps)
                and all(p["exit_code"] == 0 for p in steps[:-1]),
                "unfinished observation",
            )
            for p in steps:
                for stream in ("stdout", "stderr"):
                    h = p[stream + "_sha256"]
                    b = read(z, loc[h]) if h != EMPTY else b""
                    require(len(b) == p[stream + "_bytes"] and sha(b) == h, "stream mismatch")
            last = steps[-1]
            stderr = read(z, loc[last["stderr_sha256"]])
            require(
                log_class(stderr)["miri"]
                and b"/release/" in stderr
                and q["miri_exit_code"] == last["exit_code"] == int(side == "old")
                and log_class(stderr)["ub"] == (side == "old"),
                "unexpected historical response",
            )
            if side != "old":
                require(
                    q["fixed_endpoint_passed"] and b"panicked at" in stderr and last["stdout_bytes"] > 0,
                    "unconfirmed handled behavior",
                )
                success.add(last["stdout_sha256"])
            require((side, version) not in rows, "duplicate run")
            rows[side, version] = (
                sha(raw),
                fingerprint(q["toolchain_pre_sha256"]),
                fingerprint(q["effective_miriflags"]),
            )
    require(
        len(rows) == 6
        and len(success) == len({v[1] for v in rows.values()}) == 1
        and all(len({rows[s, m][2] for s in (*SIDES, "overlay")}) == 1 for m in ("TB", "SB")),
        "missing comparison",
    )
    return client, rows, complete


def apply_fixed(tree):
    """One known, content-addressed corrective release edit. Never interpret patch paths."""
    i = CASE
    require(
        fingerprint(tree) == FIXED
        and PATCH in {m["sha256"] for m in original(i)["members"] if "reference_fix_patch" in m["roles"]},
        "unexpected patch",
    )
    original_tree, _ = bridge.package(i, [])
    (name,) = [n for n, h in tree.items() if original_tree[n] != h]
    _, raw = bridge.package(i, [name])
    b = raw[name]
    delta = blob(PATCH).splitlines(keepends=True)
    require(len(delta) == 11 and delta[6][:1] == b"-" and delta[7][:1] == b"+", "unexpected hunk")
    header = re.match(rb"@@ -(\d+),(\d+) \+(\d+),(\d+) @@", delta[2])
    j, n, k, m = map(int, header.groups())
    lines = b.splitlines(keepends=True)
    require(
        j == k and n == m == 7 and lines[j - 1 : j + 6] == [v[1:] for v in delta[3:7] + delta[8:]],
        "unverified context",
    )
    changed = j + 2
    lines[changed] = delta[7][1:]
    updated = b"".join(lines)
    require(sha(updated) == tree[name], "wrong maintained bytes")
    manifest = json.loads(controlled(bridge.INPUT / i / "boundary.json"))
    row = manifest["files"][name]
    require(fingerprint(manifest) == visibility()[i]["route"], "unverified projection")
    old = controlled(bridge.INPUT / i / name)
    view = old.splitlines(keepends=True)
    require(view[changed] == delta[6][1:], "protected range overlaps edit")
    view[changed] = lines[changed]
    require(
        bridge.overlay(row, b, old, b"".join(view)) == tree[name],
        "fixed source cannot pass the editable boundary",
    )
    return name, updated


def run_approved(tree, create, *, case=CASE, edit=None):
    from population import original as origin_index

    i = case
    fixed, patch = VERIFIED[i]
    destroot = SEALED / "maintenance" / i
    require(fingerprint(tree) == fixed, "unrecognized maintained release")
    if i == CASE:
        n, updated = apply_fixed(tree)
    else:
        n, updated = edit
        before, _ = bridge.package(i, [])
        require(
            set(before) == set(tree)
            and [k for k in tree if tree[k] != before[k]] == [n]
            and n.endswith(".rs")
            and sha(updated) == tree[n]
            and patch
            in {m["sha256"] for m in origin_index(i)["members"] if "reference_fix_patch" in m["roles"]},
            "not the approved edit",
        )
    revision = visibility()[i]["revision"]
    c = sem.config(revision)[i]
    raw = sem.source(i, revision, c)
    original = sem.verify_arm(i, "old", revision, c)
    require(
        original["environment"] == sem.ENV
        and sem.normal.ALT is None
        and destroot.resolve() == destroot
        and SEALED in destroot.parents,
        "unexpected execution context",
    )
    if create:
        require(
            not destroot.exists() and sem.probe() == load(MAC / "environment.json"), "invalid environment"
        )
        arm, path, h = sem.archives(TASKS[i])[0]
        require(arm == "old", "unexpected package")
        destroot.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with (
            tempfile.TemporaryDirectory() as tmp,
            tempfile.TemporaryDirectory(dir=destroot.parent) as work,
        ):
            folder = Path(tmp).resolve()
            out = Path(work) / "record"
            out.mkdir(mode=0o700)
            before, inputs, features, selector, flags = sem.setup(i, "old", path, h, folder, {}, c, raw)
            require(
                not features
                and not selector
                and not flags
                and sha(inputs["Cargo.lock"]) == original["lock"]
                and sha(inputs["Cargo.toml"]) == original["manifest"]
                and inputs["src/main.rs"] == raw,
                "control differs",
            )
            dest = folder / "subject" / n
            require(
                dest.resolve() == dest
                and folder / "subject" in dest.parents
                and sha(dest.read_bytes()) == before[n],
                "edited source changed",
            )
            dest.write_bytes(updated)

            def identity():
                return {
                    p.relative_to(folder / "subject").as_posix(): sha(original_bytes(p))
                    for p in (folder / "subject").rglob("*")
                    if p.is_file() or p.is_symlink()
                }

            require(identity() == tree, "incorrect materialization")
            log = {}
            code, report = sem.f.runstep(
                folder,
                out,
                "metadata",
                ["metadata", "--format-version", "1", "--filter-platform", sem.HOST],
                log,
            )
            require(
                code == 0 and sem.f.resolve(folder, i, "old", report) == original["graph"],
                "changed dependency graph",
            )
            code, _ = sem.f.runstep(folder, out, "check", ["check", "--quiet"], log)
            require(code == 0, "cannot check maintained client")
            code, _ = sem.f.runstep(folder, out, "run", ["run", "--quiet"], log)
            require(
                identity() == tree
                and all(original_bytes(folder / "client" / k) == v for k, v in inputs.items()),
                "changed inputs after observation",
            )
            data = dict(
                edited_tree=fixed,
                registry=original["contract"],
                parent=original["receipt"],
                profile=original["profile"],
                environment=original["environment"],
                client=sha(raw),
                graph=original["graph"],
                lock=original["lock"],
                manifest=original["manifest"],
                logs=log,
                result=sem.status(log, original["expected"]),
                at=sem.datetime.datetime.now(sem.datetime.timezone.utc).isoformat(timespec="seconds"),
            )
            (out / "receipt.json").write_bytes(encoded(data))
            require(not destroot.exists(), "previous result")
            out.rename(destroot)
    proof = controlled(destroot / "receipt.json")
    d = json.loads(proof)
    require(
        d["parent"] == original["receipt"]
        and d["edited_tree"] == fixed
        and d["client"] == sha(raw)
        and d["registry"] == original["contract"]
        and all(d[k] == original[k] for k in ("profile", "environment", "graph", "lock", "manifest")),
        "evidence drift",
    )
    require(d["result"] == sem.status(d["logs"], original["expected"]), "inconsistent result")
    for k in ("metadata", "check", "run"):
        for stream in ("stdout", "stderr"):
            require(
                sha(controlled(destroot / (k + "." + stream))) == d["logs"][k][stream], "different stream"
            )
    return sha(proof), d["result"]


def maintained(create=False):
    client, rows, tree = records()
    receipt, result = run_approved(tree, create)
    require(result == "match", "behavior changed")
    g = make_goal(
        CASE,
        1,
        "H81M",
        ["release-SB", "release-TB"],
        2,
        2,
        "normal",
        [client, sorted(rows.items()), FIXED, receipt],
        dict(maintenance_verified=True),
    )
    selected = dict(
        client=client, selector=fingerprint([CASE, g["goal"], client]), route="H81M", index_role=True
    )
    details = dict(
        archive="ART-0053",
        state="normal",
        observations=6,
        checks=1,
        auxiliary=2,
        details=dict(
            historical_arms=3,
            targets_per_arm=2,
            changed_files=1,
            matched_files=len(tree),
            controlled_client=receipt,
            semantic=result,
            source=FIXED,
            miragent_method=False,
        ),
    )
    return {CASE: [(g, selected)]}, {CASE: details}


if __name__ == "__main__":
    os.umask(0o077)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--create", action="store_true")
    print(maintained(p.parse_args().create)[1])
