"""Reconcile two pinned historical cases offline. Never execute a member.

Default: compare the checked-in report. --emit: print the sanitized result.
A private case store and the original evidence volume are required.
"""
import argparse
import csv
import hashlib
import io
import json
import re
import tarfile
import zipfile
from collections import Counter
from pathlib import Path, PurePosixPath

try:
    import tomllib
except ImportError:
    import tomli as tomllib

HERE = Path(__file__).resolve().parent
EVALUATION = HERE.parents[2]
REPO = EVALUATION.parent
DATA = EVALUATION / "data"
# Immutable inner archives. Reference archives can also occur in other containers.
PINS = {
    "A-062": ("ART-0368", "0b1cc368cf989eece7c4c0009db7c2cdacaf5db50bb835c253b7f9028fa74a4f"),
    "A-074": ("ART-0364", "fb6d32364af61e820e7f8505aef0182aa9d8ebb6132ab57180fd161e10998d8c"),
}
HOST = "x86_64-unknown-linux-gnu"
PROFILE = ("debug", "release")
ARMS = ("old", "new")
PROOF_ROLES = ("target", "legal_control", "profile_probe", "supplemental")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def one(values):
    xs = list(values)
    require(len(xs) == 1, "missing or ambiguous record")
    return xs[0]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def lines(data):
    return [json.loads(s) for s in data.splitlines() if s.strip()]


def row(data, aid):
    return one(x for x in data if x["a_id"] == aid)


def read_evidence(materials, aid):
    key, pin = PINS[aid]
    directory = materials / "inventory-and-report"
    with (directory / "Miragent-Recovery-Archive-Index.csv").open(encoding="utf-8-sig", newline="") as f:
        ref = one(x for x in csv.DictReader(f) if x["artifact_id"] == key)
    require(ref["sha256"] == pin and ref["category"] == "evaluator", "archive reference")
    volume = "Miragent-Recovered-Evaluator-Evidence-part15.zip"
    require(ref["delivery_volume"] == volume, "volume mismatch")
    with zipfile.ZipFile(materials / "materials" / volume) as outer:
        info = one(f for f in outer.infolist() if f.filename == ref["delivery_member"])
        require(info.file_size == int(ref["file_size"]) <= 10000000, "container length")
        blob = outer.read(info)
    require(digest(blob) == pin, "changed evidence archive")
    return zipfile.ZipFile(io.BytesIO(blob))


def private_object(store, sha):
    require(re.fullmatch("[a-f0-9]{64}", sha), "invalid private digest")
    path = store / "objects" / sha[:2] / sha
    require(not path.is_symlink() and store.resolve() in path.resolve().parents, "object path")
    raw = path.read_bytes()
    require(digest(raw) == sha, "private object digest")
    return raw


def identity(aid, idx, hist, go):
    with (DATA / "endpoints.csv").open(encoding="utf-8-sig", newline="") as f:
        ep = row(csv.DictReader(f), aid)
    case = row(lines((DATA / "cases.jsonl").read_bytes()), aid)
    for field in ("case_id", "crate", "source_sha256", "version", "fixed_version", "reference_endpoint"):
        require(ep[field] == case[field], "catalog or endpoint mismatch")
    require(ep["case_id"] == idx["case_id"] == hist["case_id"], "wrong case")
    require(hist["snapshot_batch"] == case["snapshot_batch"] and case["track"] == "runtime", "track")
    require(go["crate"] == ep["crate"] == hist["crate_name"], "crate mismatch")
    require(ep["version"] == hist["vulnerable_version"] == hist["vulnerable_validation_version"]
            and ep["reference_endpoint"] == hist["fixed_version"]
            and go["version_pair"] == ep["version"] + " -> " + ep["reference_endpoint"], "versions")
    require(hist["main_set_frozen"] is False and hist["human_review_status"] == "deferred",
            "unexpected historical status")
    return ep


def receipts(z, idx):
    def exactly(suffix):
        return one(p for p in z.namelist() if p.endswith(suffix))

    def load(suffix):
        return json.loads(z.read(exactly(suffix)))

    go = load("gonogo-receipt.json")
    audit = load("idempotency-audit.json")
    child = exactly(".jsonl")
    appended = json.loads(z.read(one(p for p in z.namelist()
                                    if "manifest-append" in p and p.endswith("-receipt.json"))))
    require(audit["cycles"] == 2 and not audit["protected_files_changed"]
            and audit["output_sha256_cycle1"] == audit["output_sha256_cycle2"], "archive cycles")
    for name, checksum in audit["output_sha256_cycle1"].items():
        require(digest(z.read(exactly(name))) == checksum, "receipt binding")
    for proof in (audit, go):
        require(proof["checks_total"] == len(proof["checks"]) and proof["checks_failed"] == 0
                and all(x["ok"] is True for x in proof["checks"]), "unresolved archive check")
    require(appended["output_sha256"] == digest(z.read(child)) and appended["case_id"] == idx["case_id"]
            and appended["gonogo_checks"] == go["checks_total"] and appended["gonogo_status"] == go["status"]
            and appended["appended_records"] == 1, "append receipt")
    records = lines(z.read(child))
    require(len(records) == appended["output_records"], "manifest length")
    return one(r for r in records if r["case_id"] == idx["case_id"]), go


def environment(hist, go):
    env = hist["build_environment"]
    require(env["host"] == HOST and env["cargo_offline"] is True and env["MIRIFLAGS"] == env["RUSTFLAGS"] == ""
            and env["seed"].startswith("Miri default (no explicit") and go["borrow_model"].startswith("default Stacked Borrows")
            and not go["tree_borrows_used"] and not go["weakening_flags_used"], "historical environment")
    require(env["rustc"] == "1.90.0-nightly (adcb3d3b4 2025-07-31)" and env["miri"] == "rustc " + env["rustc"],
            "historical interpreter metadata")
    cargo = re.fullmatch(r"1\.90\.0-nightly \(([a-f0-9]{9}) [0-9-]+\)", env["cargo"])
    require(cargo, "historical cargo metadata")
    return {"host": HOST, "rustc": env["rustc"], "cargo_commit": cargo[1], "offline": True,
            "seed": "default", "borrow_model": "default_stacked_borrows", "extra_flags": False,
            "interpreter_version": "compiler_build_record_only"}


def release(z, ep, idx, hist, go, store, arm):
    version = ep["version" if arm == "old" else "reference_endpoint"]
    key = "source_sha256" if arm == "old" else "reference_sha256"
    pin = ep[key]
    require(pin == idx[key] == hist["package_releases"][version]["sha256"]
            == go["package_releases"][version]["sha256"], "release identity")
    pkg = ep["crate"] + "-" + version
    raw = private_object(store, pin)
    require(raw == z.read(one(n for n in z.namelist() if n.endswith("/" + pkg + ".crate"))), "release bytes")
    # Compare file bytes as opaque data, without extracting or importing them.
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as archive:
        files = {m.name: digest(archive.extractfile(m).read()) for m in archive if m.isfile()}
    source = {n.split("sources/", 1)[1]: digest(z.read(n)) for n in z.namelist()
              if "/sources/" + pkg + "/" in "/" + n and not n.endswith("/")}
    require(files and files == source, "historical source tree")
    return len(files)


def projects(z, ep, files):
    located = {}
    for path in files:
        if "/harness/" not in "/" + path or not path.endswith("/Cargo.toml"):
            continue
        root = PurePosixPath(path).parent
        arm = root.name.rsplit("-", 1)[1]
        require(arm in ARMS, "unknown project arm")
        version = ep["version" if arm == "old" else "reference_endpoint"]
        spec = tomllib.loads(z.read(path).decode())
        crate = ep["crate"]
        cfg = {"path": "../../sources/" + crate + "-" + version}
        if ep["a_id"] == "A-074":
            cfg["default-features"] = False
        require(spec["package"]["name"] == root.name and spec["dependencies"] == {crate: cfg}
                and not set(spec).intersection({"patch", "replace"}), "manifest binding")
        lock = tomllib.loads(z.read(str(root / "Cargo.lock")).decode())["package"]
        target = one(p for p in lock if p["name"] == crate)
        main = one(p for p in lock if p["name"] == root.name)
        require(len(lock) == 2 and main["dependencies"] == [crate] and main["version"] == spec["package"]["version"]
                and target["version"] == version and "source" not in target, "lock binding")
        for member, rec in files.items():
            p = PurePosixPath(member)
            if p.parent != root / "src/bin" or p.suffix != ".rs":
                continue
            require((arm, p.stem) not in located, "duplicate binary role")
            located[arm, p.stem] = (rec["sha256"], root.name, "functional_test" in rec["roles"])
    require(located and len(located) == 2 * len({name for arm, name in located}), "incomplete project pair")
    for arm, entry in located:
        require(located["old", entry][::2] == located["new", entry][::2], "different entry or role")
    return located


def outcome(text, rc, version_tag, binary):
    # A finished build and a Miri runner banner can precede a type error.
    errors = tuple(line for line in text.splitlines() if line.startswith("error"))
    require("panicked at" not in text and "timed out" not in text, "unclassified failure")
    if rc == "rc=0":
        require(text.strip() and not errors, "empty log or success with diagnostic")
        result = text.strip().splitlines()[-1]
        require(result and "Running " not in result and "warning:" not in result, "no output")
        return "normal", result
    require(rc == "rc=1" and errors and version_tag in text and "src/bin/" + binary + ".rs" in text,
            "unattributed failure")
    if errors[0].startswith("error: Undefined Behavior:"):
        require("error[" not in text, "mixed diagnostics")
        return "runtime_ub", errors
    require(errors[0].startswith("error[E0277]") and "required by" in text and "required for" in text
            and "cannot be sent" in text and "Undefined Behavior:" not in text, "unexpected type diagnostic")
    return "compile_rejection", errors


def match_legal(ep, control_sha, observed):
    # Existing public smoke tests only. They cannot substitute for paired target runs.
    directory = EVALUATION / "results/macos-arm64"
    for filename, role in (("controls.jsonl", "legal_control_only"),
                           ("reference-controls.jsonl", "reference_legal_control_only")):
        local = row(lines((directory / filename).read_bytes()), ep["a_id"])
        require(local["role"] == role and local["control_sha256"] == control_sha
                and local["archive_sha256"] == ep["source_sha256"], "local control origin")
        if role.startswith("reference"):
            require(local["case_id"] == ep["case_id"] and local["reference_sha256"] == ep["reference_sha256"]
                    and local["reference_endpoint"] == ep["reference_endpoint"], "local reference")
        require(local["matched"] is True and local["exit_code"] == 0
                and local["stdout"].strip() == local["expected_stdout"] == observed, "control output mismatch")
        require("aarch64-apple-darwin" in local["tools"]["rustc"] and local["profile"] == "dev",
                "local environment")


def matrix(z, ep, files, located, go, hist):
    # Only the main historical matrix has a second run. A duplicate archive is not a rerun.
    runs, roles, main, extra = {}, {}, Counter(), Counter()
    logs = {p for p in z.namelist() if p.endswith(".log")}
    require(logs == {p for p in files if p.endswith(".log")} and
            {p[:-4] + ".rc" for p in logs} == {p for p in z.namelist() if p.endswith(".rc")}, "log coverage")
    for path in sorted(logs):
        directory = PurePosixPath(path).parent.name
        stem = PurePosixPath(path).stem
        pattern = r"[^-]+-([^-]+)-(old|new)-(.+)__(debug|release)"
        matched = re.fullmatch(pattern, stem)
        require(matched, "invalid run naming")
        group, arm, entry, profile = matched.groups()
        _, package, functional = located[arm, entry]
        rerun = directory.endswith("-rerun")
        if group == "ctrl":
            role = "legal_control" if functional else "profile_probe"
        elif group == "ub":
            role = "target"
        else:
            role = "supplemental"
        require(roles.setdefault(entry, role) == role, "ambiguous scope")
        require(functional == (role == "legal_control"), "control mismatch")
        version = ep["version" if arm == "old" else "reference_endpoint"]
        version_tag = ep["crate"] + "-" + version
        text = z.read(path).decode()
        rc = z.read(path[:-4] + ".rc").decode().strip()
        runner = one(s for s in text.splitlines() if "cargo-miri runner " in s)
        require(runner.endswith(f"target/miri/{HOST}/{profile}/{entry}`"), "wrong runner")
        build_profile = "dev" if profile == "debug" else "release"
        require(f"Finished `{build_profile}` profile" in text and
                (package in text or version_tag in text), "profile or endpoint mismatch")
        result = outcome(text, rc, version_tag, entry)
        require((result[0] == "runtime_ub") == ("miri_ub_report" in files[path]["roles"]),
                "diagnostic classification mismatch")
        ident = (entry, arm, profile, rerun)
        require(ident not in runs, "duplicate cell")
        runs[ident] = result
        if role == "supplemental":
            require(not rerun, "unexpected supplemental rerun")
            extra[result[0]] += 1
        elif not rerun:
            signature = one(x for x in go["checks"] if x["check"].startswith(stem)
                            and "signature" in x["check"] and "rerun" in x["check"])
            require(signature["ok"] is True, "missing historical comparison")
            main[result[0]] += 1
    require(set(roles) == {k[1] for k in located}, "unrepresented entry")
    require((main["normal"], main["runtime_ub"], main["compile_rejection"], sum(extra.values())) ==
            (go["clean_cells"], go["interpreter_ub_cells"], go["compile_gate_cells"], go["derived_cells"])
            and go["panic_cells"] == 0 and sum(main.values()) == hist["repetitions"],
            "receipt and logs disagree")
    rows = []
    numbering = Counter()
    for entry in sorted(roles, key=lambda e: (PROOF_ROLES.index(roles[e]), located["old", e][0])):
        role = roles[entry]
        numbering[role] += 1
        paired = role != "supplemental"
        normal = set()
        for profile in PROFILE:
            outputs = {}
            for arm in ARMS:
                record = runs[entry, arm, profile, False]
                outputs[arm] = record[0]
                if paired:
                    require(record == runs[entry, arm, profile, True], "historical repeats differ")
                if record[0] == "normal":
                    normal.add(record[1])
            rows.append(dict(role=role, scenario=numbering[role], profile=profile, old=outputs["old"],
                             reference=outputs["new"], records_per_arm=2 if paired else 1))
            if role == "legal_control":
                require(set(outputs.values()) == {"normal"}, "invalid legal control")
            if role == "target":
                expect = "normal" if ep["a_id"] == "A-062" else "compile_rejection"
                require(outputs == {"old": "runtime_ub", "new": expect}, "historical target mismatch")
        if role == "legal_control":
            match_legal(ep, located["old", entry][0], one(normal))
        if paired:
            require(len(normal) <= 1, "output differs across clean cells")
    require(numbering["legal_control"] == 1 and numbering["target"] == 2, "unexpected scope")
    return {"main_outcomes_per_round": dict(main), "primary_cells": sum(main.values()),
            "archived_repeat_cells": sum(main.values()), "supplemental_cells": sum(extra.values()),
            "log_status_pairs": len(runs), "paired_scenarios": rows}


def reconcile(store, materials, aid):
    key, _ = PINS[aid]
    idx = json.loads((store / "cases" / aid / "index.json").read_bytes())
    with read_evidence(materials, aid) as z:
        require(len(set(z.namelist())) == len(z.namelist()), "ambiguous archive")
        hist, go = receipts(z, idx)
        ep = identity(aid, idx, hist, go)
        files, copies = {}, []
        for m in idx["members"]:
            raw = private_object(store, m["sha256"])
            name = m["member"]
            if m["artifact_id"] == key:
                require(name not in files and raw == z.read(name), "member mismatch")
                files[name] = m
            elif name.endswith(".log"):
                copies.append(m)
        for alias in copies:
            primary = one(r for name, r in files.items()
                          if PurePosixPath(name).name == PurePosixPath(alias["member"]).name
                          and "-rerun" not in name)
            require(primary["sha256"] == alias["sha256"], "archive alias mismatch")
        env = environment(hist, go)
        sizes = [release(z, ep, idx, hist, go, store, arm) for arm in ARMS]
        located = projects(z, ep, files)
        result = matrix(z, ep, files, located, go, hist)
        return {"a_id": aid, "track": "runtime", "old_version": ep["version"],
                "reference_version": ep["reference_endpoint"], "environment_as_recorded": env,
                "default_features": aid == "A-062", "release_files_old": sizes[0],
                "release_files_reference": sizes[1], "checked_private_entries": len(idx["members"]),
                "projects_including_supplemental": len({v[1] for v in located.values()}),
                "duplicate_logs_excluded": len(copies), "legal_output_matches_prior_smoke": True, **result}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path, default=REPO.parent / "Miragent-A120-private")
    parser.add_argument("--materials", type=Path, default=REPO / "Miragent-Recovered-All-Materials")
    parser.add_argument("--emit", action="store_true", help="emit the aggregate JSON to stdout")
    args = parser.parse_args()
    report = {"scope": "archived_only", "new_target_runs": 0, "approvals_granted": 0,
              "cases": [reconcile(args.private, args.materials, aid) for aid in PINS]}
    payload = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.emit:
        print(payload, end="")
    else:
        require((HERE / "history.json").read_bytes() == payload.encode(), "history snapshot differs")
        print("Historical receipt and paired-outcome checks passed for two cases.")


if __name__ == "__main__":
    main()
