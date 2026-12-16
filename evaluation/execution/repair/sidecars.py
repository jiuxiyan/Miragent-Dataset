"""Associate split status files and existing Cargo records with their original evaluation package."""

from pair_support import *

DIRECT = {"A-010": 366, "A-067": 371, "A-101": 375, "A-116": 376}
EARLY = {"A-018", "A-050", "A-115", "A-117"}
DIRECTORY = keyed([q for q in load(EX.parent / "data/endpoints.csv") if q["a_id"] in RUNTIME])
PROJECTS = defaultdict(list)
for row in map(json.loads, (EX.parent / "data/projects.jsonl").read_bytes().splitlines()):
    PROJECTS[row["a_id"]].append(row)


def legacy(i, z):
    pins = entries(i)
    targets = {}
    for q in PROJECTS[i]:
        base = "harness/" + q["original_package"]
        roots = {"old": base, "reference": base[:-3] + "new"}
        code, evidence = compare_projects(i, z, roots, allow_unlocked=i in ("A-115", "A-117"))
        require(
            evidence["old"]["manifest"] == q["original_manifest_sha256"]
            and evidence["old"]["pin"] == (q["lock_sha256"] or ""),
            "old project drift",
        )
        for name in q["src_files"]:
            h = code[name]
            if h not in pins:
                continue
            label = q["original_package"].split("-", 1)[1] + "-"
            key = label + PurePosixPath(name).stem
            require(key not in targets and h == sha(blob(h)), "entry drift")
            targets[key] = (h, evidence, roots)
    require(set(x[0] for x in targets.values()) == pins, "incomplete old identity")
    return targets


def historical_trial(i, raw, code, entry, profile, h, project, arm, receipt):
    states = log_class(raw)
    runner = [t for t in raw.splitlines() if b"cargo-miri runner " in t]
    require(
        len(runner) == 1 and runner[0].endswith(("/" + profile + "/" + entry + chr(96)).encode()),
        "different Miri binary or profile " + i,
    )
    ver = TASKS[i]["version" if arm == "old" else "reference_endpoint"]
    direct = (TASKS[i]["crate"] + "-" + ver).encode() in raw
    anchored = project.encode() in raw
    require(
        not re.search(rb"(?i)unsupported operation|timed out|test result: FAILED|could not compile", raw),
        "inconclusive result",
    )
    if states["ub"]:
        require(
            code == 1 and arm == "old" and (direct or anchored and receipt), "unmatched diagnostic " + i
        )
        return "flag", bool(direct or (anchored and receipt))
    panic = b"panicked at " in raw
    if code == 101 and panic and arm == "old" and i == "A-117":
        return "program_abort", direct
    require(code == 0 and not re.search(rb"(?m)^error(?:\[[^]]+\])?:", raw), "unstable endpoint " + i)
    if panic:
        body = blob(h)
        if i == "A-116" and receipt and b"is_err" not in body and b"catch_unwind" in body:
            return "ambiguous_control", direct or anchored
        require(
            i in {"A-050", "A-101", "A-116"}
            and all(t in body for t in (b"catch_unwind", b"is_err", b"assert")),
            "unclassified panic",
        )
        return "handled", direct or anchored
    require(not states["error"], "unclassified error")
    return "normal", direct or anchored


def inspect_json(i, z):
    by = defaultdict(list)
    matrices = []
    for n in z.namelist():
        if not n.endswith(".json"):
            continue
        raw = read(z, n)
        try:
            q = json.loads(raw)
        except (ValueError, UnicodeError):
            continue
        if type(q) is not dict:
            continue
        if "cell" in q and "log_sha" in q and "exit_code" in q:
            by[q["log_sha"]].append(q)
        matrix = q.get("matrix")
        if type(matrix) is dict and "old_ub" in matrix and q.get("checks_failed") == 0:
            matrices.append(matrix)
    if i in ("A-101", "A-116"):
        require(
            len(matrices) == 1
            and matrices[0]["old_ub"] == 6
            and matrices[0]["clean"] == 18
            and matrices[0]["cells"] == 24
            and len({fingerprint(x["env"]) for v in by.values() for x in v}) == 1,
            "no verified matrix",
        )
    return by, matrices


def evaluate(i, z, source=None):
    older = i in EARLY
    codes = legacy(i, source) if older else bound_code(i, z)
    require(codes and {p[0] for p in codes.values()} == entries(i), "incomplete source set " + i)
    known = {
        r["sha256"]
        for r in original(i)["members"]
        if r["artifact_id"] == z.archive_id and "raw_run_log" in r["roles"]
    }
    by, matrices = ({}, []) if older else inspect_json(i, z)
    trials = defaultdict(dict)
    versions = defaultdict(set)
    changed = defaultdict(dict)
    count = Counter()
    manifests = defaultdict(set)
    trees = defaultdict(set)
    for name in sorted(z.index):
        path = PurePosixPath(name)
        if path.suffix != ".log":
            continue
        r = re.fullmatch(r"(.+)-(new|old)-(.+?)(?:__|--)(debug|release)", path.stem)
        if not r:
            continue
        prefix, arm, binary, profile = r.groups()
        key = prefix + "-old-" + binary if older else binary
        if key not in codes:
            continue
        side = "old" if arm == "old" else "reference"
        h, proof, roots = codes[key]
        raw = read(z, name)
        log = sha(raw)
        st = status(z, name)
        require(st is not None, "missing status")
        rc, rc_digest = st
        project = PurePosixPath(roots[side]).name
        receipt = ""
        if i in ("A-101", "A-116"):
            pair = proof[side]
            label = TASKS[i]["version" if side == "old" else "reference_endpoint"]
            match = [
                v
                for v in by[log]
                if v["bin"] == binary
                and v["profile"] == profile
                and v["exit_code"] == rc
                and v["crate_version"] == label
                and v["arm"] == arm
                and v["cargo_lock_sha"] == pair["pin"]
            ]
            require(match, "missing process attestation " + i)
            deps = binding_checks().toml(read(z, roots[side] + "/Cargo.toml"))
            (dep,) = binding_checks()._deps(deps, TASKS[i]["crate"])
            require(
                all(
                    dep["path"].endswith("/" + v["crate_tree_path"])
                    and HASH.fullmatch(v["probe_manifest_sha"])
                    and HASH.fullmatch(v["crate_tree_sha"])
                    for v in match
                ),
                "wrong process input",
            )
            exact = [v for v in match if v["harness_source_sha"] == h]
            if not exact:
                require(
                    i == "A-116" and len(match) == 1 and match[0]["harness_source_sha"] not in entries(i),
                    "different historical input",
                )
                changed[h, profile, fingerprint(str(path.parent))][side] = match[0]["harness_source_sha"]
                continue
            manifests[side].update(v["probe_manifest_sha"] for v in exact)
            trees[side].update(v["crate_tree_sha"] for v in exact)
            versions[side].add(pair["manifest"])
            receipt = fingerprint(sorted(fingerprint(v) for v in exact))
        result, tag = historical_trial(i, raw, rc, binary, profile, h, project, side, receipt)
        if not proof[side]["pin"]:
            require(tag, "missing release binding")
        scope = (fingerprint(str(path.parent)), profile)
        require(side not in trials[h].setdefault(scope, {}), "duplicate within profile")
        trials[h][scope][side] = dict(
            state=result,
            proof=fingerprint([log, rc_digest, proof, receipt]),
            assigned=log in known,
            anchored=tag,
            code=rc,
        )
        count[result] += 1
    if by and i in ("A-101", "A-116"):
        require(
            all(
                len(tab) == 2
                and len(tab["old"]) == len(tab["reference"]) == 1
                and tab["old"] != tab["reference"]
                for tab in (manifests, trees, versions)
            ),
            "unstable release identity",
        )
        require(
            len(changed) == (6 if i == "A-116" else 0)
            and all(set(v) == set(SIDES) and len(set(v.values())) == 1 for v in changed.values()),
            "revision pairs changed",
        )
    different = bool(manifests and versions != manifests)
    generated = []
    inactive = 0
    unpaired = 0
    for h, groups in sorted(trials.items()):
        if not any(q.get("old", {}).get("state") == "flag" for q in groups.values()):
            require(
                all(
                    q["state"] in ("normal", "handled", "ambiguous_control")
                    for g in groups.values()
                    for q in g.values()
                ),
                "unscoped control",
            )
            inactive += 1
            continue
        ready = []
        extra = []
        for (bucket, profile), pair in sorted(groups.items()):
            if set(pair) != set(SIDES):
                require(
                    set(pair) == {"old"}
                    and pair["old"]["state"] == "flag"
                    and not pair["old"]["assigned"],
                    "ambiguous missing arm",
                )
                extra.append([bucket, profile, pair])
                unpaired += 1
                continue
            require(pair["reference"]["state"] in ("normal", "handled"), "unacceptable reference")
            ready.append([bucket, profile, pair])
        profiles = ["debug", "release"]
        require(
            Counter(r[1] for r in ready) == Counter({s: len(ready) // 2 for s in profiles})
            and len(ready) >= 2,
            "missing paired profiles",
        )
        for p in profiles:
            chosen = [x for _, profile, x in ready if profile == p]
            for side in SIDES:
                require(
                    any(x[side]["assigned"] for x in chosen) and any(x[side]["anchored"] for x in chosen),
                    "unconfirmed version " + i,
                )
        old = [p["old"]["state"] for _, _, p in ready]
        require("flag" in old, "wrong target role")
        if i == "A-117":
            require(
                {p: q["old"]["state"] for _, p, q in ready}
                == {"debug": "program_abort", "release": "flag"},
                "ambiguous original failure",
            )
        elif i == "A-116":
            require(set(old) == {"flag"} and len(old) in (4, 6), "unexplained run")
        else:
            require(set(old) == {"flag"}, "unexpected clean old arm")
        mods = dict(
            handled_reference=sum(q["reference"]["state"] == "handled" for _, _, q in ready),
            old_passes=sum(s == "handled" for s in old),
            old_panic_profiles=[p for _, p, q in ready if q["old"]["state"] == "program_abort"],
            historical_lock=i not in ("A-115", "A-117"),
            historical_manifest_differs=different,
        )
        generated.append(
            make_goal(
                i,
                len(generated) + 1,
                "H77",
                profiles,
                len(ready),
                len(ready),
                "normal",
                [h, z.archive_id, ready, extra, matrices],
                mods,
            )
        )
    require(set(trials) == entries(i) and generated, "unmatched original input " + i)
    return generated, dict(
        a_id=i,
        goals=len(generated),
        pairs=sum(q["old_records"] for q in generated),
        supplemental_earlier=unpaired,
        nontriggering=inactive,
        handled_reference=sum(q["handled_reference"] for q in generated),
        old_passes=sum(q["old_passes"] for q in generated),
        old_panic=sum(len(q["old_panic_profiles"]) for q in generated),
        historical_lock=generated[0]["historical_lock"],
        historical_manifest_differs=different,
        other_revision_pairs=len(changed),
    )


def recover():
    output = {}
    stats = []
    with archive(381) as src, archive(377) as z:
        for i in sorted(EARLY):
            output[i], q = evaluate(i, z, src)
            stats.append(q)
    for i, k in DIRECT.items():
        with archive(k) as z:
            output[i], q = evaluate(i, z)
            stats.append(q)
    return output, stats


if __name__ == "__main__":
    print(recover()[1])
