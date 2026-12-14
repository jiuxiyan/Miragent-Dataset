"""Verify B06 public legal controls by default. --run executes only the two pinned clients."""
import argparse
import csv
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile
import time

HERE=Path(__file__).resolve().parent
EVAL=HERE.parents[2]
sys.path.insert(0,str(EVAL))
from positive_pair import prepare, guard
from reference_controls import META, ENDPOINTS, ENDPOINT_SHA
from stage import PKG, require, sha, tomllib

TESTS={
    "A-029": ("capnp","roundtrips=3","64d83ee7547f6e771d65b64cdc885663b665f6cd7c9c707c763298f1a35af2de"),
    "A-076": ("conqueue","delivered=4","243484c5caabbd426abcd48fd9c06f37c33af78ac4861c3938aaefafab8431b7"),
}
HELD={"A-060":"package_build_script","A-066":"macro_dependency",
      "A-080":"requires_unsafe_initialization","A-101":"dependency_build_script"}
STAGES=[
    ("metadata", META),
    ("check", ["cargo","check","--quiet","--locked","--offline","--bin","paired-control"]),
    ("miri", ["cargo","miri","run","--quiet","--locked","--offline","--bin","paired-control"]),
]
SIDES={"old":("version","source_sha256"),"reference":("reference_endpoint","reference_sha256")}
SNAPSHOT=HERE/"receipts.json"
SNAPSHOT_SHA="6118205380e32fc3db2bff4fa91fadfb69941534e38f84aebf0b749d70dfcc30"
EMBED="9eb1aa714776b75c7e67e1da744b81a129b3ff919c8712b5e1b32252c1f07cc7"
CACHE_ID="index.crates.io-1949cf8c6b5b557f"
SUPPLEMENTAL="642318075d4c31461aeef62356c3539b3b8ec60da037200ae85b8e6584135984"

def isolated_cache(tmp,archive):
    """Pre-seed the one optional registry package without sharing Cargo settings."""
    from stage import put
    from reference_controls import unpack
    require(archive.is_file() and not archive.is_symlink() and sha(archive.read_bytes())==EMBED,"wrong dependency")
    cache=tmp/"cargo/registry/cache"/CACHE_ID/"embedded-io-0.7.1.crate"
    put(cache,archive.read_bytes())
    unpack(cache,EMBED,tmp/"inspection")
    for filename in ("config.json",".cache/em/be/embedded-io"):
        rel=Path("registry/index")/CACHE_ID/filename
        put(tmp/"cargo"/rel,(Path.home()/".cargo"/rel).read_bytes())

def pin_lock(client,cid):
    if cid!="A-029":
        return
    lock=client/"Cargo.lock"
    files=lock.read_text()
    dep=('dependencies = ["embedded-io"]\n\n[[package]]\n'
         'name = "embedded-io"\nversion = "0.7.1"\n'
         'source = "registry+https://github.com/rust-lang/crates.io-index"\n'
         f'checksum = "{EMBED}"\n')
    anchor='\n[[package]]\nname = "paired-control"'
    require(files.count(anchor)==1,"unexpected client lock")
    lock.write_text(files.replace(anchor,dep+anchor))

def guard_embedded(graph,cwd,name,version,tmp):
    packages={p["name"]:p for p in graph["packages"]}
    require(len(graph["packages"])==3 and set(packages)=={"paired-control",name,"embedded-io"},"unexpected closure")
    subject=packages[name]
    root=packages["paired-control"]
    io=packages["embedded-io"]
    require(subject["version"]==version and subject["source"] is None and root["source"] is None
            and Path(subject["manifest_path"])==cwd.parent/"subject/Cargo.toml"
            and Path(root["manifest_path"])==cwd/"Cargo.toml"
            and [Path(t["src_path"]) for t in root["targets"]]==[cwd/"src/main.rs"],"unexpected client or subject")
    require(graph["resolve"]["root"]==root["id"] and io["version"]=="0.7.1" and
            io["source"]=="registry+https://github.com/rust-lang/crates.io-index","wrong cache binding")
    dep=tmp/"cargo/registry/src"/CACHE_ID/"embedded-io-0.7.1"
    require(Path(io["manifest_path"])==dep/"Cargo.toml" and
            all((dep/p.relative_to(tmp/"inspection")).read_bytes()==p.read_bytes()
                for p in (tmp/"inspection").rglob("*") if p.is_file()),"unexpected dependency bytes")
    deps={p["id"]:p["dependencies"] for p in graph["resolve"]["nodes"]}
    require(deps=={root["id"]:[subject["id"]],subject["id"]:[io["id"]],io["id"]:[]},
            "unreviewed dependencies")
    require(not any(set(t["kind"]) & {"custom-build","proc-macro"} for p in packages.values()
                    for t in p["targets"]),"build hook")


def endpoints():
    require(sha(ENDPOINTS.read_bytes())==ENDPOINT_SHA,"unrecognized endpoint table")
    return {c["a_id"]:c for c in csv.DictReader(ENDPOINTS.read_text().splitlines())}

def source(c,side,reference):
    v,h=SIDES[side]
    root=PKG/"cases"/c["a_id"]/"source" if side=="old" else reference
    path=root/(c["crate"]+"-"+c[v]+".crate")
    require(path.is_file() and not path.is_symlink() and sha(path.read_bytes())==c[h],"unexpected release")
    return path

def inspect(c,side,reference):
    """Read package declarations without invoking a build or any historical program."""
    path=source(c,side,reference)
    with tarfile.open(path,"r:gz") as tar:
        def read(name):
            key=path.stem+"/"+name
            member=tar.getmember(key)
            require(member.isfile() and member.size<2_000_000,"unexpected member")
            return tar.extractfile(member).read()
        raw=read("Cargo.toml")
        manifest=tomllib.loads(raw.decode())
        pkg=manifest["package"]
        require((pkg["name"],pkg["version"])==(c["crate"],c[SIDES[side][0]]),"package identity")
        cid=c["a_id"]
        deps=manifest.get("dependencies",{})
        if cid=="A-060":
            require(pkg.get("build")=="build.rs" and "rustc_version" in manifest["build-dependencies"],"build script drift")
        if cid=="A-066":
            require("ouroboros_macro" in deps and not deps["ouroboros_macro"].get("optional"),"macro drift")
        if cid=="A-080":
            require(b"pub unsafe fn assign" in read("src/lib.rs"),"initialization API drift")
        if cid=="A-101":
            require("num-traits" in deps and not deps["num-traits"].get("optional"),"dependency drift")
        if cid in TESTS:
            require(not pkg.get("build") and not manifest.get("build-dependencies")
                    and not manifest.get("lib",{}).get("proc-macro")
                    and all(s.get("optional",False) for s in deps.values()),"unapproved dependency or build")
        return sha(raw)

def pinned(cid):
    data=(HERE/(cid+".rs")).read_bytes()
    require(sha(data)==TESTS[cid][2],"unapproved control")
    return data

def snapshot(client):
    lib=client.parent/"subject"
    hashes=[(path.relative_to(lib).as_posix(),sha(path.read_bytes())) for path in sorted(lib.rglob("*")) if path.is_file()]
    return dict(subject_sha256=sha(json.dumps(hashes,separators=(",",":")).encode()),
                control_sha256=sha((client/"src/main.rs").read_bytes()),
                manifest_sha256=sha((client/"Cargo.toml").read_bytes()),
                lock_sha256=sha((client/"Cargo.lock").read_bytes()))

def run_one(tmp,c,side,reference,env):
    cid=c["a_id"]
    name,expected,_=TESTS[cid]
    require(name==c["crate"],"wrong subject")
    v,h=SIDES[side]
    release=source(c,side,reference)
    client=prepare(tmp/cid,side,c[v],release,c[h],True,pinned(cid))
    pin_lock(client,cid)
    before=snapshot(client)
    phases=[]
    features=None
    for stage,cmd in STAGES:
        t=time.monotonic()
        p=subprocess.run(cmd,cwd=client,env=env,capture_output=True,timeout=180)
        record=dict(stage=stage,elapsed_ms=round(1000*(time.monotonic()-t)),exit_code=p.returncode,
                    warnings=sum(s.startswith(b"warning:") for s in p.stderr.splitlines()),
                    stderr_sha256=sha(p.stderr))
        phases.append(record)
        if p.returncode:
            print(cid,side,stage,"failed",file=sys.stderr)
            break
        if stage=="metadata":
            graph=json.loads(p.stdout)
            if cid=="A-029":
                guard_embedded(graph,client,name,c[v],tmp)
            else:
                guard(graph,client,name,c[v])
            subject=next(pkg for pkg in graph["packages"] if pkg["name"]==name)
            node=next(node for node in graph["resolve"]["nodes"] if node["id"]==subject["id"])
            require([Path(t["src_path"]) for t in subject["targets"] if "lib" in t["kind"]]
                    ==[client.parent/"subject/src/lib.rs"],"unexpected library binding")
            features=sorted(node["features"])
    require(snapshot(client)==before,"changed source, control or lock")
    ok=stage=="miri" and p.returncode==0 and p.stdout==(expected+"\n").encode()
    print(cid,side,stage,"matched" if ok else "incomplete",flush=True)
    return dict(a_id=cid,side=side,archive_sha256=c[h],phases=phases,features=features,
                observed_stdout_sha256=sha(p.stdout) if stage=="miri" else None,matched=ok,**before)

def run(reference,embedded):
    table=endpoints()
    manifests={cid:{side:inspect(table[cid],side,reference) for side in SIDES} for cid in sorted(set(TESTS)|set(HELD)|{"A-089"})}
    with tempfile.TemporaryDirectory() as temp:
        tmp=Path(temp).resolve()
        require(not any((d/".cargo"/f).exists() for d in [tmp,*tmp.parents] for f in ("config","config.toml")),
                "unexpected directory configuration")
        isolated_cache(tmp,embedded)
        env={k:os.environ[k] for k in ("PATH","HOME","RUSTUP_HOME","RUSTUP_TOOLCHAIN") if k in os.environ}
        env.update(TMPDIR=str(tmp),CARGO_HOME=str(tmp/"cargo"),CARGO_NET_OFFLINE="true",
                   RUSTUP_NO_UPDATE_CHECK="1",RUSTFLAGS="",MIRIFLAGS="")
        def tool(*args):
            return subprocess.check_output(args,cwd=tmp,env=env,text=True,timeout=30).strip()
        tools=dict(rustc=tool("rustc","-vV"),cargo=tool("cargo","-V"),miri=tool("cargo","miri","--version"))
        rows=[run_one(tmp,table[cid],side,reference,env) for cid in TESTS for side in SIDES]
    return dict(role="public_legal_control",profile="dev",seed="default",flags=[],offline=True,
                default_features=True,repetitions=1,tools=tools,rows=rows,not_run=HELD,embedded_sha256=EMBED,release_manifests=manifests)

def check(data,reference=None):
    table=endpoints()
    require(data["role"]=="public_legal_control" and data["not_run"]==HELD and
            data["profile"]=="dev" and data["flags"]==[] and data["offline"] is True
            and data["seed"]=="default" and data["repetitions"]==1 and data["default_features"] is True,
            "unexpected scope")
    require(data["embedded_sha256"]==EMBED and set(data["release_manifests"])==set(TESTS)|set(HELD)|{"A-089"},"incomplete coverage")
    for cid, digests in data["release_manifests"].items():
        require(set(digests)==set(SIDES),"release pair")
        for side,digest in digests.items():
            require(re.fullmatch("[0-9a-f]{64}",digest),"manifest digest")
            if reference or side=="old":
                require(inspect(table[cid],side,reference)==digest,"manifest drift")
    bykey={(r["a_id"],r["side"]):r for r in data["rows"]}
    require(len(data["rows"])==4 and set(bykey)=={(cid,s) for cid in TESTS for s in SIDES},"repeated or missing endpoint")
    with tempfile.TemporaryDirectory() as temp:
        for (cid,side), row in bykey.items():
            c=table[cid]
            name,expected,pin=TESTS[cid]
            v,h=SIDES[side]
            require(c["crate"]==name and row["archive_sha256"]==c[h] and
                    row["control_sha256"]==sha(pinned(cid))==pin,"release or control drift")
            expected_features=["alloc","default","std"] if cid=="A-029" else []
            require(row["features"]==expected_features,"unexpected features")
            require([p["stage"] for p in row["phases"]]==[s for s,_ in STAGES] and
                    all(type(p["exit_code"]) is int and p["exit_code"]==0 and
                        type(p["elapsed_ms"]) is int and p["elapsed_ms"]>=0 for p in row["phases"]),
                    "incomplete phase")
            require(row["matched"] is True and row["observed_stdout_sha256"]==sha((expected+"\n").encode()),"behavior")
            if reference or side=="old":
                release=source(c,side,reference)
                client=prepare(Path(temp)/cid,side,c[v],release,c[h],True,pinned(cid))
                pin_lock(client,cid)
                require(all(row[k]==value for k,value in snapshot(client).items()),"changed tree, client or lock")

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--reference",type=Path,help="local reference release directory")
    ap.add_argument("--embedded",type=Path,help="pinned embedded-io 0.7.1 archive for offline runs")
    ap.add_argument("--run",type=Path,help="write a fresh JSON receipt, requires --reference")
    args=ap.parse_args()
    if args.run:
        require(args.reference and not args.run.exists(),"need reference and new output")
        require(args.embedded,"need pinned dependency archive")
        result=run(args.reference,args.embedded)
        with args.run.open("x",encoding="utf8") as fh:
            json.dump(result,fh,indent=2,sort_keys=True)
            fh.write("\n")
    result_bytes=(args.run or SNAPSHOT).read_bytes()
    if not args.run:
        require(sha(result_bytes)==SNAPSHOT_SHA,"unexpected release snapshot")
    check(json.loads(result_bytes),args.reference)
    held=(HERE/"held.json").read_bytes()
    require(sha(held)==SUPPLEMENTAL,"supplemental observation changed")
    record=json.loads(held)
    require(record["decision"]=="held" and record["a_id"]=="A-089" and
            [(p["side"],p["matched"]) for p in record["individual_runs"]]==[("old",False),("reference",True)],
            "unexpected supplemental result")
    item=endpoints()["A-089"]
    for attempt in record["individual_runs"]:
        require(attempt["archive_sha256"]==item[SIDES[attempt["side"]][1]],"supplemental release mismatch")
    print("B06 verified: 2 matched pairs, 1 unmatched pair held, 4 not run.")
