"""Compare only the 15 previously approved benign inputs to published reference releases.

By default, check saved receipts without executing Rust. --reference-dir also
verifies each reference archive. --run FILE requires that directory and the same
nightly toolchain as the old-arm receipts. Use a new output file for each run.
"""
import argparse
from collections import Counter
import io
import json
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile

from controls import EXPECTED
from extra_controls import CHECKS, HOST, SAVED, verify as verify_extra
from stage import DATA, PKG, put, require, rows, sha, stage, sums, tomllib, verified
from verify import SOURCE_SUMS, readcsv

RECEIPTS = SAVED.with_name("reference-controls.jsonl")
ENDPOINTS = DATA / "endpoints.csv"
ENDPOINT_SHA = "3a176ec829a8d0058382536123f491536f3ce87cc88691cbad47545b685ede33"
COMMAND = ["cargo", "miri", "run", "--quiet", "--locked", "--offline", "--bin"]
META = ["cargo", "metadata", "--format-version", "1", "--locked", "--offline"]
CONTROL = {cid: ("project-01" if cid == "A-062" else "project-02", "legal_control", expected)
           for cid, expected in EXPECTED.items()}
CONTROL.update(CHECKS)


def unpack(path, digest, dest):
    """Accept only pinned releases, regular files and a single matching top-level prefix."""
    require(not path.is_symlink() and path.is_file(), "missing original archive: " + path.name)
    raw = path.read_bytes()
    require(sha(raw) == digest, "reference archive hash mismatch: " + path.name)
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as archive:
        for member in archive:
            prefix, _, rel = member.name.partition("/")
            require(prefix == path.stem and member.isfile() and "\\" not in rel
                    and not set(rel.split("/")) & {"", ".", ".."}, "invalid archive member")
            put(dest / rel, archive.extractfile(member).read())
    manifest = tomllib.loads((dest / "Cargo.toml").read_text(encoding="utf8"))
    package = manifest["package"]
    require(path.stem == package["name"] + "-" + package["version"], "unexpected release")
    require(not package.get("build") and not (dest / "build.rs").exists()
            and not manifest.get("lib", {}).get("proc-macro"), "unexpected build target")


def repin(lock, row):
    """Only the subject version changes in the temporary two-package lock."""
    before = tomllib.loads(lock)
    packages = before["package"]
    target = [p for p in packages if p["name"] == row["crate"]]
    require(len(packages) == 2 and len(target) == 1 and not any("source" in p for p in packages)
            and target[0]["version"] == row["version"], "unexpected baseline lock")
    target[0]["version"] = row["reference_endpoint"]
    updated = lock.replace('version = "' + row["version"] + '"',
                           'version = "' + row["reference_endpoint"] + '"')
    require(tomllib.loads(updated) == before, "lock drift")
    return updated.encode()


def prepare(root, reference_dir):
    require(sha((PKG / "SHA256SUMS").read_bytes()) == SOURCE_SUMS
            and sha(ENDPOINTS.read_bytes()) == ENDPOINT_SHA, "unknown source or endpoint index")
    cases = {x["a_id"]: x for x in rows("cases.jsonl")}
    endpoints = {x["a_id"]: x for x in readcsv(ENDPOINTS)}
    old = [json.loads(s) for s in RECEIPTS.with_name("controls.jsonl").read_text().splitlines()]
    old.extend(verify_extra(SAVED))
    by_id = {r["a_id"]: r for r in old}
    require(len(old) == 15 and set(by_id) == set(CONTROL), "wrong old-arm set")
    projects, index = rows("projects.jsonl"), sums()
    for cid in sorted(CONTROL):
        case, row, baseline = cases[cid], endpoints[cid], by_id[cid]
        name, binary, expected = CONTROL[cid]
        require(all(case[k] == row[k] for k in ("case_id", "crate", "version", "source_sha256",
                                                "reference_endpoint")), "identity mismatch")
        verified(case["source_archive"], index)
        dest = root / cid
        staged = stage(case, [p for p in projects if p["a_id"] == cid], dest, index)
        target = next(r for r in staged if r["project"] == name)
        cwd = dest / "checks" / name
        src = "src/legal.rs" if cid == "A-084" else f"src/bin/{binary}.rs"
        control_hash = sha((cwd / src).read_bytes())
        common = dict(a_id=cid, project=name, archive_sha256=row["source_sha256"],
                      control_sha256=control_hash, profile="dev", miriflags="", rustflags="",
                      seed="default", expected_stdout=expected, tools=old[0]["tools"])
        require(all(baseline[k] == v for k, v in common.items())
                and baseline["role"] == "legal_control_only" and baseline["matched"] is True
                and baseline["command"] == COMMAND + [binary] and baseline["exit_code"] == 0
                and baseline["stdout"] == expected + "\n"
                and "host: " + HOST in common["tools"]["rustc"].splitlines(), "baseline drift")
        lock = cwd / "Cargo.lock"
        lock.write_bytes(repin(lock.read_text(encoding="utf8"), row))
        (dest / "subject").rename(dest / "original")
        if reference_dir:
            archive = reference_dir / (row["crate"] + "-" + row["reference_endpoint"] + ".crate")
            unpack(archive, row["reference_sha256"], dest / "subject")
        yield cwd, dict(common, case_id=row["case_id"], role="reference_legal_control_only",
                        version=row["version"], reference_endpoint=row["reference_endpoint"],
                        reference_sha256=row["reference_sha256"], source=src,
                        manifest_sha256=target["manifest_sha256"], old_lock_sha256=target["lock_sha256"],
                        lock_sha256=sha(lock.read_bytes()), features=target["features"],
                        default_features=target["default_features"], baseline_stdout=baseline["stdout"])


def guard(meta, cwd, row):
    packages = meta["packages"]
    expected = {cwd / "Cargo.toml", cwd.parents[1] / "subject/Cargo.toml"}
    require(len(packages) == 2 and {Path(p["manifest_path"]) for p in packages} == expected
            and all(p["source"] is None for p in packages), "unexpected dependency")
    root = meta["resolve"]["root"]
    project = next(p for p in packages if p["id"] == root)
    subject = next(p for p in packages if p["id"] != root)
    direct = next(n for n in meta["resolve"]["nodes"] if n["id"] == root)
    require(Path(project["manifest_path"]) == cwd / "Cargo.toml"
            and subject["version"] == row["reference_endpoint"]
            and direct["dependencies"] == [subject["id"]], "wrong reference binding")
    require(not any(set(t["kind"]) & {"custom-build", "proc-macro"}
                    for p in packages for t in p["targets"]), "forbidden build step")
    bins = [Path(t["src_path"]) for t in project["targets"] if "bin" in t["kind"]
            and t["name"] == CONTROL[row["a_id"]][1]]
    require(bins == [cwd / row["source"]], "wrong control binary")


def classify(row):
    if row["metadata_exit_code"] != 0:
        return "metadata_blocked"
    if row["check_exit_code"] != 0:
        return "compile_failed"
    if row["exit_code"] != 0:
        return "miri_command_failed"
    return "matched" if row["stdout"] == row["baseline_stdout"] else "output_mismatch"


def commands(cid):
    binary = CONTROL[cid][1]
    return [META, ["cargo", "check", "--quiet", "--locked", "--offline", "--bin", binary],
            COMMAND + [binary]]


def run(path, reference_dir):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        env = {k: os.environ[k] for k in ("PATH", "HOME", "RUSTUP_HOME", "RUSTUP_TOOLCHAIN")
               if k in os.environ}
        env.update(TMPDIR=str(root), CARGO_HOME=str(root / "cargo"), CARGO_NET_OFFLINE="true",
                   MIRIFLAGS="", RUSTFLAGS="")

        def version(*args):
            return subprocess.check_output(args, cwd=root, env=env, text=True, timeout=60).strip()

        tools = {"rustc": version("rustc", "-vV"), "cargo": version("cargo", "-V"),
                 "miri": version("cargo", "miri", "--version")}

        def redact(text):
            return text.replace(str(root), "<TEMP>").replace(str(Path.home()), "<HOME>")

        with path.open("x", encoding="utf8") as out:
            for cwd, row in prepare(root, reference_dir):
                require(row["tools"] == tools, "use the recorded baseline toolchain")
                row.update(commands=[], metadata_exit_code=None, check_exit_code=None,
                           exit_code=None, stdout=None, stderr=None)
                for key, cmd in zip(("metadata_", "check_", ""), commands(row["a_id"])):
                    r = subprocess.run(cmd, cwd=cwd, env=env, text=True, capture_output=True, timeout=180)
                    row["commands"].append(cmd)
                    row[key + "exit_code"] = r.returncode
                    row[key + "stderr"] = redact(r.stderr)
                    if key == "metadata_" and r.returncode == 0:
                        guard(json.loads(r.stdout), cwd, row)
                    else:
                        row[key + "stdout"] = redact(r.stdout)
                    if r.returncode:
                        break
                require(sha((cwd / "Cargo.lock").read_bytes()) == row["lock_sha256"], "lock changed")
                row["status"] = classify(row)
                row["matched"] = row["status"] == "matched"
                out.write(json.dumps(row, ensure_ascii=False) + "\n")
                print(row["a_id"], row["status"], flush=True)


def verify(path=RECEIPTS, reference_dir=None):
    items = [json.loads(line) for line in path.read_text(encoding="utf8").splitlines()]
    require(len(items) == len(CONTROL), "unexpected receipt count")
    with tempfile.TemporaryDirectory() as tmp:
        prepared = prepare(Path(tmp).resolve(), reference_dir)
        for (_, expected), row in zip(prepared, items):
            cid = expected["a_id"]
            require(all(row[k] == v for k, v in expected.items()), "identity mismatch: " + cid)
            active = True
            count = 0
            for prefix in ("metadata_", "check_", ""):
                code = row[prefix + "exit_code"]
                if not active:
                    require(code is None and row.get(prefix + "stdout") is None
                            and row.get(prefix + "stderr") is None, "unexpected phase: " + cid)
                    continue
                count += 1
                require(type(code) is int and isinstance(row[prefix + "stderr"], str), "missing phase")
                if prefix != "metadata_" or code:
                    require(isinstance(row[prefix + "stdout"], str), "missing output")
                active = code == 0
            require(row["commands"] == commands(cid)[:count] and row["status"] == classify(row)
                    and row["matched"] is (row["status"] == "matched"), "inconsistent status: " + cid)
    return items


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference-dir", type=Path)
    parser.add_argument("--run", type=Path, help="run with local archives, saving to a new file")
    args = parser.parse_args()
    if args.run:
        require(args.reference_dir, "provide --reference-dir")
        run(args.run, args.reference_dir)
    print(Counter(row["status"] for row in verify(args.run or RECEIPTS, args.reference_dir)))
