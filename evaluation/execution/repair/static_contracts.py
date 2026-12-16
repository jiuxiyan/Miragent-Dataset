"""Check recorded compile differentials against exact client diagnostics and both legal observations."""

from population import *
from source_records import PINS
import method_bridge as mb
import fr_core as fr
from intake import gate
from difflib import SequenceMatcher
from functools import lru_cache

STATIC = "miragent-compile-v1"
ROLES = {"compile_target", "legal_control", "private_regression"}
ARMS = ("old", "reference", "maintenance")
REGISTRY = SEALED / "checks" / "compiler.json"


def diagnostics(output, graph):
    require(
        type(graph) is dict and type(graph.get("resolve")) is dict and graph["resolve"].get("root"),
        "missing client package",
    )
    root = graph["resolve"]["root"]
    rows = [json.loads(line) for line in output.splitlines() if line.strip()]
    errors = [e for e in rows if e.get("message", {}).get("level") == "error"]
    codes = []
    locations = []
    unexpected = False
    for err in errors:
        diag = err["message"]
        value = (diag.get("code") or {}).get("code") or "unknown"
        codes.append(value)
        if err.get("package_id") != root:
            unexpected = True
        for p in diag["spans"]:
            if p["is_primary"]:
                locations.append([value, p["file_name"], p["line_start"], p["column_start"]])
    return dict(
        codes=sorted(codes),
        primary=len({tuple(x[1:]) for x in locations}),
        locations=fr.mark(sorted(locations)),
        different_package=unexpected,
    )


def verdict(rule, code, diagnostic, normal_exit, stdout, stderr):
    require(
        type(code) is int and 0 <= code <= 255 and (normal_exit is None or type(normal_exit) is int),
        "invalid exit status",
    )
    if rule["role"] == "compile_target":
        require(
            normal_exit is None and stdout is None and stderr is None, "compile-only target must not run"
        )
        if code == 0:
            return "accepted_by_compiler"
        if code != 101 or diagnostic != rule["diagnostic"]:
            return "different_diagnostic"
        return "pass"
    if code != 0:
        return "legal_build_failed"
    require(
        type(normal_exit) is int and type(stdout) is bytes and type(stderr) is bytes,
        "incomplete legal observation",
    )
    if re.search(
        rb"(?i)unsupported operation|timed out|internal compiler error|could not execute process", stderr
    ):
        return "inconclusive"
    if (
        normal_exit != 0
        or diagnostic["codes"]
        or re.search(rb"(?m)^error(?:\[.*?\])?:|test result: FAILED", stderr)
    ):
        return "legal_failed"
    return "pass" if sha(stdout) == rule["stdout"] else "behavior_changed"


def inputs(i, create=False):
    from input_views import assemble

    bundle, info, extra = assemble(i, None)
    require(info["previous"] and not extra, "new projection")
    require(
        all(p.resolve() == p and (SEALED / "compile-inputs" / i) in p.parents for p in bundle),
        "unexpected private path",
    )
    compare(bundle, create and not (SEALED / "compile-inputs" / i).exists())
    return info


def maintained_tree(i, doc):
    files = json.loads(controlled(mb.COMPILE_INPUT / i / "boundary.json"))["files"]
    require(
        {n: v["visible"] for n, v in files.items()}
        == {n: v["sha256"] for n, v in doc["visibility"]["files"].items()},
        "different compile projection",
    )
    allowed = set(doc["editable_paths"])
    changes = doc["change"]
    require(set(changes) <= allowed == set(files), "unapproved file")
    original, data = mb.package(i, changes)
    for n, v in changes.items():
        path = PRIVATE / "cases" / i / v["file"]
        require(path.resolve() == path and PRIVATE / "cases" / i in path.parents, "changed path")
        fixed = original_bytes(path)
        view = controlled(mb.COMPILE_INPUT / i / n)
        a, b, c = [q.split(b"\n") for q in (data[n], fixed, view)]
        projected = []
        for op, u, j, y, z in SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
            projected.extend(c[u:j] if op == "equal" else b[y:z])
        digest = mb.overlay(files[n], data[n], view, b"\n".join(projected))
        require(
            digest == v["sha256"] == sha(fixed) and digest != original[n], "unverified historical edit"
        )
        original[n] = digest
    return original


def stored(i, sid, client, side, number, h, edited):
    typed = i in ("A-075", "A-119")
    folder = PRIVATE / ("type-checks" if typed else "library-checks") / sid / side / str(number)
    require(folder.resolve() == folder and PRIVATE in folder.parents, "wrong private evidence folder")
    body = original_bytes(folder / "receipt.json")
    r = json.loads(body)
    base = "reference" if side == "reference" else "old"
    require(
        sha(body) == h
        and r["client"] == client
        and r["matched"]
        and (r["a_id"], r["scenario_id"], r.get("side", r.get("arm")), r["round"])
        == (i, sid, side, number)
        and r.get("profile", r.get("environment")) == ENV
        and r["archive"] == PINS[i, base]["archive_sha256"],
        "receipt scope mismatch",
    )
    evidence = {}
    for f, digest in r["evidence"].items():
        require(Path(f).name == f and (folder / f).resolve() == folder / f, "changed path")
        raw = original_bytes(folder / f)
        require(sha(raw) == digest, "changed object")
        evidence[f] = raw
    reads = json.loads(evidence["compiler-inputs.json"])
    require(r.get("compiler_inputs", r.get("readset")) == fr.mark(reads), "wrong compiler inputs")
    if side in ("old", "maintenance"):
        tree = edited if side == "maintenance" else mb.package(i, [])[0]
        require(
            all(tree.get(n) == h for n, h in reads.items()) and (typed or r["tree"] == fr.mark(tree)),
            "different library sources",
        )
    parsed = diagnostics(
        evidence["cargo-output.jsonl" if typed else "check.out"],
        json.loads(evidence["graph.json" if typed else "metadata.out"]),
    )
    require(
        parsed["codes"] == sorted(r.get("error_codes", r.get("errors")))
        and not parsed["different_package"]
        and parsed["primary"] == r["primary"],
        "diagnostic mismatch",
    )
    out = evidence.get("miri.stdout" if typed else "miri.out")
    err = evidence.get("miri.stderr" if typed else "miri.err")
    return (
        dict(
            code=r["exit_code"],
            diagnostic=parsed,
            normal_exit=r.get("normal_exit"),
            stdout=out,
            stderr=err,
        ),
        r["lock"],
        reads,
    )


def bind(i, create=False):
    project = inputs(i, create)
    root = PRIVATE / "cases" / i
    doc = load(root / "packet.bulk.json")
    profile = doc["profiles"]["baseline"]
    edited = maintained_tree(i, doc)
    origin = gate.checked(root, doc["change_origin"], True)
    cal = gate.checked(root, profile["calibration"], True)
    trace = gate.checked(root, cal["read_trace"], True)
    changes = {n: edited[n] for n in doc["change"]}
    require(
        changes == cal["read_files"] == origin["changed"] == trace["maintenance_change"]
        and profile["environment"]["platform_sha256"] == ENV,
        "inconsistent calibration",
    )
    prior = keyed(EX / "p5/compile/scenarios.csv", "scenario_id")
    rules = []
    measured = []
    audit = {}
    req = []
    for sid, c in sorted(profile["checks"].items()):
        role = gate.checked(root, c["old"], True)["role"]
        client = c["client"]["sha256"]
        trail = {s: trace["arm_receipts"][s][sid] for s in ARMS}
        runs = {}
        locks = defaultdict(set)
        inputs_by = {}
        for arm in ARMS:
            require(len(trail[arm]) == 3, "incomplete observations")
            for number, h in enumerate(trail[arm], 1):
                m, lock, reads = stored(i, sid, client, arm, number, h, edited)
                runs[arm, number] = m
                locks[arm].add(lock)
                inputs_by[arm, number] = reads
                if arm == "maintenance":
                    require(
                        all(reads.get(k) == v for k, v in changes.items()), "maintenance file not read"
                    )
        (lock,) = locks["old"]
        require(locks["maintenance"] == {lock} and len(locks["reference"]) == 1, "historical lock drift")
        expected = runs["reference", 1]
        if role == "compile_target":
            prior_rule = prior[sid]
            diag = expected["diagnostic"]
            require(
                diag["codes"] == [prior_rule["diagnostic"]] * int(prior_rule["diagnostics_per_round"])
                and diag["primary"] == int(prior_rule["primary_positions_per_round"])
                and all(m["stdout"] is m["stderr"] is None for m in runs.values()),
                "historical target changed",
            )
            output = None
        else:
            require(role in ROLES and len(expected["stdout"]) > 0, "no success marker")
            output = sha(expected["stdout"])
            diag = None
        spec = dict(
            a_id=i,
            scenario=sid,
            role=role,
            environment=ENV,
            configuration=fr.mark(profile["environment"]),
            lock=lock,
            client=client,
            diagnostic=diag,
            stdout=output,
            history=fr.mark(trail),
        )
        binding = fr.mark(spec)
        rules.append(dict(**spec, binding=binding))
        req.append(dict(slot=sid, role=role, binding=binding))
        outcomes = Counter()
        for (arm, number), e in runs.items():
            outcome = verdict(spec, **e)
            require(
                outcome
                == ("accepted_by_compiler" if role == "compile_target" and arm == "old" else "pass"),
                "unconfirmed contract " + i,
            )
            outcomes[arm, outcome] += 1
        audit[sid] = dict(
            role=role,
            old="accepted" if role == "compile_target" else "pass",
            reference="pass",
            maintenance="pass",
            rounds=3,
            evidence=fr.mark(trail),
        )
        measured.extend(h for hset in trail.values() for h in hset)
    require({s["role"] for s in req} == ROLES, "lost control")
    task = fr.seal(
        dict(
            a_id=i,
            group=TASKS[i]["isolation_group"],
            schema=STATIC,
            old=PINS[i, "old"]["source_tree"],
            input=project["route"],
            requirements=req,
        )
    )
    return (
        task,
        rules,
        measured,
        dict(
            a_id=i,
            task=task["id"],
            files=project["files"],
            changed=len(changes),
            targets=sum(x["role"] == "compile_target" for x in req),
            controls=sum(x["role"] != "compile_target" for x in req),
            old="failed_differential",
            reference="pass",
            maintenance="pass",
            source_only=fr.mark(edited),
            receipts=len(measured),
            identity=fr.mark(audit),
        ),
    )


def verify(create=False):
    os.umask(0o077)
    tasks = []
    cases = []
    registry = []
    used = []
    for i in sorted(SCORES):
        t, rs, hs, data = bind(i, create)
        tasks.append(t)
        cases.append(data)
        registry.extend(rs)
        used.extend(hs)
    require(
        len(set(used)) == len(used) == 135 and len(keyed(registry, "binding")) == len(registry) == 15,
        "duplicate or missing receipts",
    )
    catalog = encoded(registry)
    compare({REGISTRY: catalog}, create and not REGISTRY.exists())
    result = dict(schema=STATIC, tasks=tasks, suite=fr.mark(sorted(t["id"] for t in tasks)))
    info = dict(
        schema=STATIC,
        compile_cases=len(tasks),
        roles=dict(Counter(q["role"] for q in registry)),
        files=sum(q["files"] for q in cases),
        changed=sum(q["changed"] for q in cases),
        observations=len(used),
        suite=result["suite"],
        registry=sha(catalog),
        runtime_FR_credit=0,
        method_trials=0,
        rate=None,
    )
    publish(
        87,
        {
            "compile.json": encoded(result),
            "compiled.csv": table(cases),
            "compile-summary.json": encoded(info),
        },
        create,
    )
    return info


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--create", action="store_true")
    print(verify(p.parse_args().create))
