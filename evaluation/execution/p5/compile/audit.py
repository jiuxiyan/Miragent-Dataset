"""Read only archived records. No compilation, execution of case files, extraction, or network."""
import argparse
from collections import defaultdict
import csv
from hashlib import sha256
import io
import json
from pathlib import Path, PurePosixPath as P
import re
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
EX = HERE.parents[1]
E = EX.parent
REPO = E.parent
ART = {"A-075": "0173", "A-078": "0174", "A-082": "0175", "A-119": "0172"}
SUMMARIES = ("compile-differential-summary.json", "cross-thread-witness-summary.json",
             "miri-semantic-summary.json")
# Per-scenario diagnostic counts and distinct primary positions, then the old,
# reference and common non-subject dependency counts, then semantic test counts.
EXPECTED = {
    "A-075": ([(2, 2), (1, 1)], (1, 1, 1), 4),
    "A-078": ([(2, 2), (1, 1)], (11, 11, 6), 5),
    "A-082": ([(3, 2), (3, 2)], (52, 60, 50), 5),
    "A-119": ([(5, 5)], (0, 0, 0), 4),
}
NOTES = {
    "A-075": ("两份正式摘要各有一组，参考端每轮分别有 2 与 1 条客户端主诊断。单个额外依赖的锁元组一致，尚缺本地依赖实际装载证明。",
              "核对本地依赖字节和作用域，补两端同配置回执、独立合法回归与人工审批。"),
    "A-078": ("两组拒绝各自稳定。两端各有 11 条额外依赖，按名称、版本、校验值仅 6 条相同。同源组还含 A-061、094。",
              "逐项解释依赖变化，隔离同源资料并核对两组预期约束，补独立回归与人工审批。"),
    "A-082": ("每组每轮 3 条主诊断只落在 2 个源位置。历史语义检查使用宽松来源且停用借用、泄漏检查。探针材料未计入。",
              "复核两组诊断各自约束与依赖变化，按批准配置补独立合法回归和工作树绑定，再人工复核。"),
    "A-119": ("两端均关闭默认特性且未加特性，参考端每轮 5 条主诊断。另启一项可选特性后 3 轮接受，单列为配置对照。",
              "明确拟评配置及兼容性边界，保留配置对照，补独立回归、双端工作树绑定与审批。"),
}


def check(ok, reason="evidence mismatch"):
    if not ok:
        raise ValueError(reason)


def digest(blob):
    return sha256(blob).hexdigest()


def table(path, key="a_id", pin=None):
    raw = path.read_bytes()
    check(not pin or digest(raw) == pin, "input checksum")
    records = list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
    result = {r[key]: r for r in records}
    check(len(records) == len(result), "duplicate ID")
    return result


def primary_locations(stderr, archive, root):
    # Never export excerpts, coordinates or filenames. Check the actual rendered
    # excerpt against its matching archived client, not just the error code.
    blocks = stderr.split("error[E0277]")[1:]
    check(blocks and not re.search(r"^error: (?!could not compile)", stderr, re.M))
    check(re.findall(r"^error\[(\w+)\]", stderr, re.M) == ["E0277"] * len(blocks))
    points = []
    for block in blocks:
        check(all(s in block for s in ("trait", "implemented", "required")))
        match = re.match(r"[^\n]*\n\s+--> (src/[^:]+):(\d+):(\d+)\n\s+\|\n\s*(\d+) \| ([^\n]+)", block)
        check(match, "missing client span")
        src, line, column, lineno, excerpt = match.groups()
        check(line == lineno and ".." not in P(src).parts and src.endswith(".rs"))
        original = archive.read(root + src).decode().splitlines()[int(line) - 1]
        check(excerpt.strip() and original.strip() == excerpt.strip() and 0 < int(column) <= len(original))
        points.append((src, line, column))
    return tuple(points)


def semantic(run, z, root, out, err, weak):
    check(run["returncode"] == 0 and run["interpreter_only"] and "error: Undefined Behavior" not in err)
    flags = set(run["miriflags"].split())
    expected = ({"-Zmiri-permissive-provenance", "-Zmiri-disable-stacked-borrows", "-Zmiri-ignore-leaks"}
                if weak else {"-Zmiri-tree-borrows"})
    check(flags == expected, "semantic configuration")
    test = run["test"]
    check(P(test).name == test)
    source = z.read(root + "tests/" + test + ".rs").decode()
    names = re.findall(r"^test (\S+) \.\.\. ok$", out, re.M)
    n = run["semantic_control_test_count"]
    check(len(names) == len(set(names)) == n == source.count("#[test]"))
    check(f"{n} passed; 0 failed" in out)
    for name in names:
        marker = "fn " + name.split("::")[-1] + "("
        check(source.count(marker) == 1)
        body = source.split(marker)[1].split("#[test]")[0]
        check(re.search(r"\bassert(?:_eq|_ne)?!\s*\(", body), "missing assertion marker")
    return re.sub(r"finished in [\d.]+s", "finished", out)


def audit_one(cid, z, ep):
    try:
        import tomllib
    except ImportError:
        import tomli as tomllib
    names = z.namelist()
    check(len(set(names)) == len(names))
    def one(predicate):
        found = [p for p in names if predicate(p)]
        check(len(found) == 1, "ambiguous member")
        return found[0]
    def obj(p):
        return json.loads(z.read(p))
    manifest = obj(one(lambda p: p.endswith("/harness-manifest.json")))
    check(manifest["case_id"] == ep["case_id"])
    env = [obj(p) for p in names if "toolchain" in P(p).name and p.endswith(".json")]
    check(env and all("nightly-2025-08-01" in x["toolchain"] for x in env))
    for x in env:
        vs = str(x.get("versions", x))
        check(all(s in vs for s in ("rustc 1.90.0-nightly (adcb3d3b4", "cargo 1.90.0-nightly (9b296973b",
                                    "miri 0.1.0 (adcb3d3b4c")), "toolchain drift")
    hosts = [x for x in env if "x86_64-unknown-linux-gnu" in str(x)]
    check(bool(hosts) == (cid in {"A-075", "A-119"}), "toolchain host metadata")
    probes = [p for p in names if p.endswith(".log") and "probe-" in p
              and b"error: Undefined Behavior" in z.read(p)]
    check(len(probes) == int(cid == "A-082"), "extra log classification")
    pairs = {}
    inputs = {}
    dependencies = {}
    sites = {}
    controls = defaultdict(set)
    normalized = set()
    optin = set()
    for basename in SUMMARIES:
        files = [p for p in names if p.endswith("/" + basename)]
        if cid != "A-075" and basename == SUMMARIES[1]:
            check(not files)
            continue
        check(len(files) == 1)
        doc = obj(files[0])
        check(doc["repetitions"] == 3)
        for run in doc.get("runs", doc.get("receipts")):
            label, rnd = run["label"], run["round"]
            check(rnd in (1, 2, 3) and not run["timed_out"] and not run["native_candidate_execution"])
            arm = "old" if "vulnerable" in label else "ref"
            opt = "optin" in label
            check((arm == "old") != ("fixed" in label))
            check(not opt or (cid == "A-119" and arm == "ref"))
            role = basename == SUMMARIES[2]
            version = ep["version" if arm == "old" else "reference_endpoint"]
            command = run["command"]
            if isinstance(command, list):
                command = " ".join(command)
            check(all(arg in command.split() for arg in ("--offline", "--locked")))
            check(("miri test" if role else "check") in command and "--release" not in command)
            where = "/".join(P(run["cwd"]).parts[-2:])
            root = one(lambda p: p.endswith("/" + where + "/Cargo.toml"))[:-10]
            projects = [r for r in manifest["projects"] if P(r["path"]).name == P(run["cwd"]).name]
            check(len(projects) == 1 and projects[0]["version"] == run.get("version", version) == version)
            project = projects[0]
            check(not project["native_candidate_execution"])
            cargo = tomllib.loads(z.read(root + "Cargo.toml").decode())
            spec = cargo["dependencies"][ep["crate"]]
            check(spec["path"].endswith(version) and spec["default-features"] is project["default_features"] is False)
            features = tuple(sorted(spec.get("features", [])))
            check(features == tuple(sorted(project["features"])) and len(features) == int(cid != "A-119" or opt))
            lock = tomllib.loads(z.read(root + "Cargo.lock").decode())["package"]
            target = [p for p in lock if p["name"] == ep["crate"]]
            check(len(target) == 1 and target[0]["version"] == version and "source" not in target[0])
            deps = frozenset((p["name"], p["version"], p.get("checksum")) for p in lock
                             if p["name"] not in {ep["crate"], cargo["package"]["name"]})
            check(dependencies.setdefault(arm, deps) == deps, "inconsistent dependency pins")
            src = tuple(sorted((p[len(root):], digest(z.read(p))) for p in names
                               if p.startswith((root + "src/", root + "tests/")) and p.endswith(".rs")))
            check(src)
            suffix = ("/" + run["name"] + ".stderr" if "name" in run else
                      f"/compile-differential-runs/round-{rnd}/{label}/stderr.txt")
            err = one(lambda p: p.endswith(suffix) and digest(z.read(p)) == run["stderr_sha256"])
            out = err[:-6] + "stdout" if "name" in run else err[:-10] + "stdout.txt"
            check(digest(z.read(out)) == run["stdout_sha256"])
            stderr, stdout = z.read(err).decode(), z.read(out).decode()
            if role:
                check(not opt and rnd not in controls[arm])
                controls[arm].add(rnd)
                check(inputs.setdefault("legal", (src, features)) == (src, features))
                check(run["semantic_control_test_count"] == EXPECTED[cid][2])
                normalized.add(semantic(run, z, root, stdout, stderr, cid == "A-082"))
                continue
            if arm == "old" or opt:
                check(run["returncode"] == 0 and not re.search(r"^error(?:\[|:)", stderr, re.M))
            if opt:
                check(rnd not in optin and src in pairs)
                optin.add(rnd)
                continue
            slots = pairs.setdefault(src, {"old": set(), "ref": set()})
            check(rnd not in slots[arm])
            slots[arm].add(rnd)
            check(inputs.setdefault(src, features) == features)
            if arm == "ref":
                check(run["returncode"] == 101)
                spans = primary_locations(stderr, z, root)
                check(sites.setdefault(src, spans) == spans)
                check(len(spans) == run.get("e0277_count", len(spans)))
    check(controls == {"old": {1, 2, 3}, "ref": {1, 2, 3}} and len(normalized) == 1)
    check(optin == ({1, 2, 3} if cid == "A-119" else set()))
    check(all(r == {1, 2, 3} for pair in pairs.values() for r in pair.values()))
    check(all(inputs["legal"][0] != src and inputs["legal"][1] == inputs[src] for src in pairs))
    observed = [(len(sites[src]), len(set(sites[src]))) for src in pairs]
    old, ref = dependencies["old"], dependencies["ref"]
    check(observed == EXPECTED[cid][0] and (len(old), len(ref), len(old & ref)) == EXPECTED[cid][1])


def inspect_archives(materials, endpoints):
    archive = table(materials / "inventory-and-report/Miragent-Recovery-Archive-Index.csv", "artifact_id",
                    "24f083d11b8824dbfae876872dc5229a775381befa9f8d69ebf7eefd1f9e1f6a")
    path = materials / "materials/Miragent-Recovered-Evaluator-Evidence-part15.zip"
    raw = path.read_bytes()
    check(digest(raw) == "dfc272c07da25e130f712c8da4beb8afc2dbd932140a18964308822e688cc010")
    with ZipFile(io.BytesIO(raw)) as outer:
        for cid, key in ART.items():
            item = archive["ART-" + key]
            check(item["delivery_volume"] == path.name)
            blob = outer.read(item["delivery_member"])
            check(digest(blob) == item["sha256"])
            with ZipFile(io.BytesIO(blob)) as z:
                audit_one(cid, z, endpoints[cid])


def public_tables(materials=None):
    p3 = table(EX / "p3/bindings/compile.csv", pin="103935d8776888536bb1d0e718241825e9f652002a357b5be0a734973ad9bf3f")
    eps = table(E / "data/endpoints.csv", pin="3a176ec829a8d0058382536123f491536f3ce87cc88691cbad47545b685ede33")
    p4 = table(EX / "p4/dispositions.csv")
    inputs = table(EX / "p4/input-audit.csv")
    review = json.loads((EX / "p5/review-scan.json").read_text())["cases"]
    check(set(p3) == set(ART) == {k for k, v in p4.items() if v["track"] == "compile"})
    if materials:
        inspect_archives(materials, eps)
    cases, scenes = [], []
    for cid, (counts, deps, tests) in EXPECTED.items():
        prior, stage, ep = p3[cid], p4[cid], eps[cid]
        check(prior["old_version"] == ep["version"] and prior["reference_endpoint"] == ep["reference_endpoint"])
        check(int(prior["scenario_pairs"]) == len(counts))
        check(int(prior["old_accept"]) == int(prior["reference_diagnostic_reject"]) == len(counts) * 3)
        check(int(prior["historical_legal_old_runs"]) == int(prior["historical_legal_reference_runs"]) == 3)
        check(int(prior["historical_test_executions_per_side"]) == tests * 3)
        check(int(prior["reference_optin_accept"]) == (3 if cid == "A-119" else 0))
        check(prior["weakened_semantics"] == str(cid == "A-082"))
        check(int(prior["excluded_probe_with_ub"]) == int(cid == "A-082"))
        check(inputs[cid]["release"] == "held_for_review" and stage["target_replay"] == "not_run")
        check(stage["regression_semantics"] == "unconfirmed" and review[cid] == "no_record")
        finding, action = NOTES[cid]
        cases.append(dict(a_id=cid, split_group=stage["split_group"], scenario_count=len(counts),
                          g1_identity="group_scope_pending" if cid == "A-078" else "historical_linked",
                          g2_visibility="held", g3_comparability="weakened" if cid == "A-082" else "historical_only",
                          g4_regression="independence_unconfirmed", g5_binding="unverified", g6_review="no_record",
                          old_extra_lock_entries=deps[0], reference_extra_lock_entries=deps[1], shared_lock_entries=deps[2],
                          semantic_suite="relaxed" if cid == "A-082" else "tree_borrows",
                          historical_legal_old_runs=3, historical_legal_reference_runs=3, tests_per_run=tests,
                          reference_optin_accept=int(prior["reference_optin_accept"]),
                          finding=finding, next_step=action, decision="hold"))
        for i, (messages, unique) in enumerate(counts, 1):
            scenes.append(dict(a_id=cid, scenario_id=f"{cid}-C{i:02d}", source_ordinal=i, old_accept=3,
                               reference_reject=3, diagnostic="E0277", diagnostics_per_round=messages,
                               primary_positions_per_round=unique, default_features="false",
                               enabled_feature_count=int(cid != "A-119"), decision="hold"))
    return cases, scenes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--materials", type=Path, help="recount from the original archive directory")
    parser.add_argument("--write", action="store_true", help="requires original archives")
    args = parser.parse_args()
    check(not args.write or args.materials, "require original evidence to write")
    tables = public_tables(args.materials)
    for name, rows in zip(("cases.csv", "scenarios.csv"), tables):
        s = io.StringIO()
        w = csv.DictWriter(s, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
        path = HERE / name
        if args.write:
            path.write_bytes(s.getvalue().encode())
        check(path.read_bytes() == s.getvalue().encode(), "published table drift")
    print("4 held compile cases, 7 scenarios. " + ("Originals recounted." if args.materials else "Tables checked."))


if __name__ == "__main__":
    main()
