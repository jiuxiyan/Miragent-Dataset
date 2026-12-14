"""Optional paired runs of two new benign controls, never the historical failure inputs."""
import argparse
import json
import os
import subprocess
import tempfile
from pathlib import Path

from reference_controls import ENDPOINTS, ENDPOINT_SHA, META, unpack
from stage import HERE, PKG, put, require, sha, sums, verified, tomllib
from verify import SOURCE_SUMS, readcsv

# Control hashes are separate from the original, already recorded controls.
CONTROLS = {
    "A-062": ("intaglio", True, "observations=7 unique=4", "ed0ded35dd51d87cc73df975aa7255ceb7a4669c6b7c96301cf962e23a3b7bca"),
    "A-074": ("atom", False, "rounds=4 held=46", "e4756866f9bcfd6a12002ca05235f77e4eb269f6ee3590db3966d44a5580df1a"),
}


def prepare(root, label, version, archive, digest, use_default, code):
    """Each side has a new two-package workspace and identical client code."""
    dest = root / label
    client = dest / "client"
    subject = dest / "subject"
    unpack(archive, digest, subject)
    name = tomllib.loads((subject / "Cargo.toml").read_text(encoding="utf-8"))["package"]["name"]
    require(archive.name == f"{name}-{version}.crate", "package and endpoint disagree")
    manifest = ('[package]\nname="paired-control"\nversion="0.0.0"\nedition="2021"\n'
                'publish=false\n[workspace]\n[dependencies]\n'
                f'{name} = {{ path = "../subject", default-features = {str(use_default).lower()} }}\n')
    lock = ('version = 4\n\n[[package]]\n'
            f'name = "{name}"\nversion = "{version}"\n\n'
            '[[package]]\nname = "paired-control"\nversion = "0.0.0"\n'
            f'dependencies = ["{name}"]\n')
    put(client / "Cargo.toml", manifest.encode())
    put(client / "Cargo.lock", lock.encode())
    put(client / "src" / "main.rs", code)
    return client


def guard(data, cwd, name, version):
    manifests = {Path(p["manifest_path"]): p for p in data["packages"]}
    root = manifests[cwd / "Cargo.toml"]
    subject = manifests[cwd.parent / "subject" / "Cargo.toml"]
    require(len(data["packages"]) == 2 and root["id"] == data["resolve"]["root"] and
            subject["name"] == name and subject["version"] == version, "wrong package")
    edge = next(x for x in data["resolve"]["nodes"] if x["id"] == root["id"])
    require(edge["dependencies"] == [subject["id"]], "unexpected dependency")
    require(all(x["source"] is None for x in data["packages"]), "registry dependency")
    require(not any(set(t["kind"]) & {"custom-build", "proc-macro"}
                    for p in data["packages"] for t in p["targets"]), "unexpected build target")
    require([Path(t["src_path"]) for t in root["targets"] if "bin" in t["kind"]]
            == [cwd / "src/main.rs"], "unexpected control program")


def run(cwd, env, row, tmp):
    commands = [META, ["cargo", "check", "--quiet", "--locked", "--offline", "--bin", "paired-control"],
                ["cargo", "miri", "run", "--quiet", "--locked", "--offline", "--bin", "paired-control"]]
    phases = []
    lock = sha((cwd / "Cargo.lock").read_bytes())
    for phase, cmd in zip(("metadata", "compile", "control"), commands):
        proc = subprocess.run(cmd, cwd=cwd, env=env, text=True, capture_output=True, timeout=180)
        sanitize = lambda s: s.replace(str(tmp), "<TEMP>").replace(str(Path.home()), "<HOME>")
        phases.append(dict(phase=phase, command=cmd, exit_code=proc.returncode,
                           stdout=None if phase=="metadata" else sanitize(proc.stdout),
                           stderr=sanitize(proc.stderr)))
        if proc.returncode:
            break
        if phase == "metadata":
            guard(json.loads(proc.stdout), cwd, row["crate"], row["version"])
    require(sha((cwd / "Cargo.lock").read_bytes()) == lock, "lock changed")
    require(sha((cwd / "src/main.rs").read_bytes()) == row["control_sha256"], "control changed")
    row.update(phases=phases, lock_sha256=lock, matched=(phase=="control" and not proc.returncode
               and proc.stdout == row["expected_stdout"]+"\n"))
    return row


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--reference-dir", required=True, type=Path)
    ap.add_argument("--output", required=True, type=Path, help="new private JSONL path")
    args = ap.parse_args()
    output = args.output.resolve()
    require(HERE.parent not in output.parents and not output.exists(), "provide a new path outside checkout")
    require(sha(ENDPOINTS.read_bytes())==ENDPOINT_SHA and sha((PKG/"SHA256SUMS").read_bytes())==SOURCE_SUMS,
            "unexpected snapshot")
    index = sums()
    endpoints = {r["a_id"]: r for r in readcsv(ENDPOINTS)}
    results = []
    with tempfile.TemporaryDirectory() as folder:
        tmp = Path(folder).resolve()
        env = {k: os.environ[k] for k in ("PATH", "HOME", "RUSTUP_HOME", "RUSTUP_TOOLCHAIN") if k in os.environ}
        env.update(TMPDIR=str(tmp), CARGO_HOME=str(tmp/"cargo"), CARGO_NET_OFFLINE="true",
                   MIRIFLAGS="", RUSTFLAGS="")
        def version(*cmd):
            return subprocess.check_output(cmd,cwd=tmp,env=env,text=True,timeout=60).strip()
        tools = dict(rustc=version("rustc","-vV"), cargo=version("cargo","-V"),
                     miri=version("cargo","miri","--version"))
        for cid, (name, use_default, expected, pinned) in CONTROLS.items():
            c = endpoints[cid]
            require(name==c["crate"], "control mapping")
            code = (HERE/"adjudication"/"public-controls"/(cid+".rs")).read_bytes()
            require(sha(code)==pinned, "unknown public control")
            for side, v, key in [("old",c["version"],"source_sha256"),
                                 ("reference",c["reference_endpoint"],"reference_sha256")]:
                fn = f"{name}-{v}.crate"
                if side=="old":
                    rel = f"cases/{cid}/source/{fn}"
                    verified(rel,index)
                    archive=PKG/rel
                else:
                    archive=args.reference_dir.resolve()/fn
                cwd = prepare(tmp/cid, side, v, archive, c[key], use_default, code)
                result=dict(a_id=cid,case_id=c["case_id"],side=side,crate=name,version=v,
                            archive_sha256=c[key],control_sha256=pinned,tools=tools,expected_stdout=expected,
                            role="additional_public_control",profile="dev",flags=[],default_features=use_default)
                results.append(run(cwd,env,result,tmp))
    with output.open("x",encoding="utf8") as stream:
        for result in results:
            stream.write(json.dumps(result,ensure_ascii=False)+"\n")
    for cid in CONTROLS:
        pair=[r for r in results if r["a_id"]==cid]
        print(cid, "matched" if len(pair)==2 and all(r["matched"] for r in pair) else "incomplete")
    if not all(r["matched"] for r in results):
        raise SystemExit(1)


if __name__=="__main__":
    main()
