"""Run or verify six additional benign controls on the original macOS arm64 snapshot.

No test sources are changed. A-036 exercises the old API only. A-042 covers
only the safe-decode feature set. These are smoke tests, not repair oracles.
"""
import argparse
import json
import os
import subprocess
import tempfile
from pathlib import Path

from stage import HERE, PKG, require, rows, sha, stage, sums
from verify import SOURCE_SUMS, readcsv


# Expected outputs fixed before execution. A-065 prints the first two owned
# WyRand instances' values modulo 3, a deliberately weak behavioral check.
# A-084 sums 0..49. A-118 consumes words 1, 2, 3 and 4 from the toy generator.
CHECKS = {
    "A-036": ("project-02", "in_bounds", "i_tree in-bounds accessor clean: 7"),
    "A-042": ("project-01", "control_all_literal", "control-all-literal: Ok len=3 bytes=[61, 34, 39]"),
    "A-065": ("project-01", "legal_seeded_instances", "seeded a=2 b=1 instances=2"),
    "A-068": ("project-02", "legal_control", "ref-swap legal control clean: 11 22 Some(22) Some(11)"),
    "A-084": ("project-01", "legal", "B214_LEGAL_CLEAN value=1225"),
    "A-118": ("project-01", "legal_small_fill", "[4, 0, 0] 2 3 ()"),
}
HOST = "aarch64-apple-darwin"
SAVED = HERE / "results/macos-arm64/extra-controls.jsonl"


def prepare(root):
    require(sha((PKG / "SHA256SUMS").read_bytes()) == SOURCE_SUMS, "unreviewed input version")
    cases = {c["a_id"]: c for c in rows("cases.jsonl")}
    projects = rows("projects.jsonl")
    preflight = {(r["a_id"], r["project"]): r for r in readcsv(SAVED.with_name("preflight.csv"))}
    index = sums()
    for cid, (name, binary, expected) in CHECKS.items():
        case = cases[cid]
        dest = root / cid
        staged = stage(case, [r for r in projects if r["a_id"] == cid], dest, index)
        target = next(r for r in staged if r["project"] == name)
        old = preflight[cid, name]
        require(old["typecheck"] == "passed" and old["lock_sha256"] == target["lock_sha256"], cid)
        cwd = dest / "checks" / name
        src = "src/legal.rs" if cid == "A-084" else f"src/bin/{binary}.rs"
        if cid == "A-042":
            require("safe-decode" in target["features"], "wrong feature set")
        else:
            require("#![forbid(unsafe_code)]" in (cwd / src).read_text(), cid)
        yield cwd, {
            "a_id": cid, "case_id": case["case_id"], "project": name, "role": "legal_control_only",
            "archive_sha256": case["source_sha256"], "control_sha256": sha((cwd / src).read_bytes()),
            "source": src, "manifest_sha256": target["manifest_sha256"],
            "lock_sha256": target["lock_sha256"], "features": target["features"],
            "default_features": target["default_features"], "profile": "dev", "miriflags": "",
            "rustflags": "", "seed": "default", "repetitions": 1, "expected_stdout": expected,
            "command": ["cargo", "miri", "run", "--quiet", "--locked", "--offline", "--bin", binary],
        }


def verify(path):
    receipts = [json.loads(line) for line in path.read_text(encoding="utf8").splitlines()]
    require(len(receipts) == len(CHECKS), "unexpected number of extra controls")
    with tempfile.TemporaryDirectory() as tmp:
        for (_, expected), receipt in zip(prepare(Path(tmp).resolve()), receipts):
            cid = expected["a_id"]
            require(all(receipt[k] == v for k, v in expected.items()), "input drift: " + cid)
            tools = receipt["tools"]
            require("host: " + HOST in tools["rustc"].splitlines() and tools["cargo"] and tools["miri"], cid)
            require(receipt["matched"] is True and receipt["exit_code"] == 0
                    and receipt["stdout"] == expected["expected_stdout"] + "\n", cid)
    return receipts


def run(path):
    require(not path.exists(), "use a new output path")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        env = {k: os.environ[k] for k in ("PATH", "HOME", "RUSTUP_HOME", "RUSTUP_TOOLCHAIN")
               if k in os.environ}
        env.update(TMPDIR=str(root), CARGO_HOME=str(root / "cargo"), CARGO_NET_OFFLINE="true",
                   MIRIFLAGS="", RUSTFLAGS="")
        def capture(*args, cwd=root):
            return subprocess.check_output(args, cwd=cwd, env=env, text=True, timeout=60).strip()

        tools = {"rustc": capture("rustc", "-vV"), "cargo": capture("cargo", "-V"),
                 "miri": capture("cargo", "miri", "--version")}
        require("host: " + HOST in tools["rustc"].splitlines(), "unexpected host for these controls")
        with path.open("x", encoding="utf8") as output:
            for cwd, receipt in prepare(root):
                meta = json.loads(capture("cargo", "metadata", "--format-version", "1",
                                          "--locked", "--offline", cwd=cwd))
                packages = meta["packages"]
                expected = {cwd / "Cargo.toml", cwd.parents[1] / "subject/Cargo.toml"}
                require(len(packages) == 2 and {Path(p["manifest_path"]) for p in packages} == expected
                        and all(p["source"] is None for p in packages), "unexpected dependency")
                targets = [t for p in packages for t in p["targets"]]
                require(not any(set(t["kind"]) & {"proc-macro", "custom-build"} for t in targets),
                        "unexpected executable build dependency")
                bins = [Path(t["src_path"]) for t in targets if "bin" in t["kind"]
                        and t["name"] == receipt["command"][-1]]
                require(bins == [cwd / receipt["source"]], "unexpected binary binding")
                result = subprocess.run(receipt["command"], cwd=cwd, env=env, text=True,
                                        capture_output=True, timeout=180)
                ok = result.returncode == 0 and result.stdout == receipt["expected_stdout"] + "\n"
                receipt.update(tools=tools, exit_code=result.returncode, stdout=result.stdout,
                               stderr=result.stderr.replace(str(root), "<TEMP>").replace(str(Path.home()), "<HOME>"),
                               matched=ok)
                output.write(json.dumps(receipt, ensure_ascii=False) + "\n")
                print(receipt["a_id"], ok, result.returncode, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, help="run controls into a new file instead of checking saved evidence")
    args = parser.parse_args()
    if args.run:
        run(args.run)
    print("Verified extra controls:", len(verify(args.run or SAVED)))
