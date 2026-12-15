"""Offline verification of reviewed normal clients on two pinned release transitions."""
from pathlib import Path
from hashlib import sha256
import importlib.util
import argparse
import json
import os
import sys
from tempfile import TemporaryDirectory
from time import monotonic

HERE = Path(__file__).resolve().parent
EX = HERE.parents[1]
BASE = EX / 'next/pilots/compile'
BINDINGS = HERE / 'bindings.json'
IDS = ("A-119", "A-075")
BIN = {"A-119":"bytemuck", "A-075":"conquer-once"}
REPLAY = "cc25b2b5adbd66e7d03675afb57830a58bc310588c9ed60c2350036e8fdb9901"
TOOLS = BASE / "replay.py"


def require(cond, reason):
    if not cond:
        raise ValueError(reason)


def sha(b):
    return sha256(b).hexdigest()


def digest(obj):
    return sha(json.dumps(obj,sort_keys=True,separators=(",",":")).encode())


def module(path,pin):
    require(path.is_file() and not path.is_symlink() and sha(path.read_bytes())==pin, "program pin")
    spec=importlib.util.spec_from_file_location("prior",path)
    obj=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


prior=module(TOOLS,REPLAY)
raw=prior.raw


def inventory(folder):
    result={}
    for p in sorted(folder.rglob("*")):
        require(not p.is_symlink() and (p.is_file() or p.is_dir()), "indirect object")
        if p.is_file():
            result[p.relative_to(folder).as_posix()]=sha(p.read_bytes())
    require("Cargo.toml" in result and "src/lib.rs" in result, "unbound subject")
    return result


def transition(old,ref):
    """Canonical whole-file changeset identity. Never serialize changed paths or contents."""
    return [[n,old.get(n),ref.get(n)] for n in sorted(set(old)|set(ref)) if old.get(n)!=ref.get(n)]


def apply(subject,reference,before,after):
    changes=transition(before,after)
    require(changes and inventory(subject)==before and inventory(reference)==after, "transition preimage")
    for n,prev,new in changes:
        dest=subject/n
        require(not dest.is_symlink() and subject in dest.resolve().parents, "untrusted path")
        if prev is not None:
            require(sha(dest.read_bytes())==prev, "file preimage")
            dest.unlink()
        if new is not None:
            data=(reference/n).read_bytes()
            require(sha(data)==new, "file replacement")
            prior.put(dest,data)
    require(inventory(subject)==after,"postimage mismatch")
    return dict(change_sha256=digest(changes), before=sha(raw(before)), after=sha(raw(after)),
                changed_files=len(changes))


def compiler_inputs(client, package, folder, manifest):
    # Cross-check each compiler-reported source against the approved tree.
    expected=package.replace("-","_")
    files=[p for p in (client/"target/debug/deps").glob("*.d") if p.stem.split("-")[0]==expected]
    dep=prior.one(files)
    sources={}
    for line in dep.read_text().splitlines():
        if not line.startswith("#") and ": " in line and ".rmeta" in line.split(": ",1)[0]:
            for token in line.split(": ",1)[1].split():
                path=(client/token).resolve()
                require(folder in path.parents and path.is_file(), "compiler cited foreign bytes")
                n=path.relative_to(folder).as_posix()
                h=sha(path.read_bytes())
                require(h==manifest.get(n), "compiler input differs")
                sources[n]=h
    require("src/lib.rs" in sources,"no compiler source trace")
    return sources


def program(client,paths,pins,env,cid,role,side,prior_row,delta):
    subj=BIN[cid]
    code=client/"src/main.rs"
    definition=client/"Cargo.toml"
    require(sha(code.read_bytes())==prior_row["client_sha256"] and
            sha(definition.read_bytes())==prior_row["manifest_sha256"],"client drift")
    require(not (client/"target").exists(), "shared cache")
    prior.command(["cargo","generate-lockfile","--offline"],client,env)
    lock=client/"Cargo.lock"
    require(sha(lock.read_bytes())==prior_row["lock_sha256"],"lock drift")
    phases=[]
    depinfo={}
    for step,cmd in prior.COMMANDS:
        args=cmd+["--offline","--locked"]
        start=monotonic()
        proc=prior.command(args,client,env)
        elapsed=round((monotonic()-start)*1000)
        phases.append(dict(stage=step,exit=proc.returncode,command_sha256=digest(args),elapsed_ms=elapsed))
        if step=="metadata":
            graph=prior.check_graph(json.loads(proc.stdout),paths)
            require(graph==prior_row["active"],"graph drift")
        elif step=="check":
            reports=[json.loads(x) for x in proc.stdout.splitlines()]
            artifacts=[x for x in reports if x["reason"]=="compiler-artifact"]
            require(len(artifacts)==len(paths), "incomplete artifact set")
            for pkg,(folder,*_) in paths.items():
                artifact=prior.one(x for x in artifacts if Path(x["manifest_path"]).resolve()==folder/"Cargo.toml")
                expected=folder/"src"/("main.rs" if pkg=="normal-check" else "lib.rs")
                require(not artifact["fresh"] and Path(artifact["target"]["src_path"]).resolve()==expected,
                        "compiler selected unexpected entry")
                if pkg!="normal-check":
                    depinfo[pkg]=compiler_inputs(client,pkg,folder,pins[pkg])
        else:
            expected=(prior.PUBLIC[cid] if role=="legal_control" else "pass")+"\n"
            require(proc.stdout==expected, "normal behavior mismatch")
            output=sha(proc.stdout.encode())
        require(all(inventory(paths[p][0])==v for p,v in pins.items()) and
                sha(lock.read_bytes())==prior_row["lock_sha256"] and sha(code.read_bytes())==prior_row["client_sha256"]
                and sha(definition.read_bytes())==prior_row["manifest_sha256"],"worktree changed")
    trees={name:sha(raw(manifest)) for name,manifest in pins.items()}
    require(trees==prior_row["trees"],"prior normal tree mismatch")
    binding=dict(a_id=cid,role=role,arm=side,scenario_id=cid+"-P52-"+("01" if role=="legal_control" else "02"),
                 version=prior_row["version"],archive_sha256=prior_row["archive_sha256"],
                 change_sha256=delta["change_sha256"],source_tree_sha256=trees[subj],
                 graph_sha256=digest(graph),depinfo_sha256=digest(depinfo),
                 compiler_input_count={pkg:len(files) for pkg,files in depinfo.items()},
                 client_sha256=prior_row["client_sha256"],manifest_sha256=prior_row["manifest_sha256"],
                 lock_sha256=prior_row["lock_sha256"],behavior_sha256=output,matched=True)
    return dict(**binding,phases=phases,binding_sha256=digest(binding)),depinfo


def run_pair(root,ep,role,dep,env,idx):
    cid=ep["a_id"]
    name=ep["crate"]
    subject=root/"subject"
    ref=root/"reference_bytes"
    old_path=prior.REPO/"Miragent-A120/cases"/cid/"source"/(name+"-"+ep["version"]+".crate")
    ref_path=prior.REPO/"reference"/(name+"-"+ep["reference_endpoint"]+".crate")
    prior.unpack(old_path,ep["source_sha256"],subject)
    prior.unpack(ref_path,ep["reference_sha256"],ref)
    before,after=inventory(subject),inventory(ref)
    changes=transition(before,after)
    delta=dict(change_sha256=digest(changes), before=sha(raw(before)), after=sha(raw(after)),
               changed_files=len(changes))
    if cid=="A-075":
        prior.put(root/(prior.DEP+".crate"),dep)
        prior.unpack(root/(prior.DEP+".crate"),prior.DEP_SHA,root/"dep")
    code=prior.pin((BASE if role=="legal_control" else prior.PRIV)/(cid+".rs"),prior.PINS[cid][prior.ROLES.index(role)])
    require(code.startswith(b"#![forbid(unsafe_code)]"),"unexpected client")
    rows=[]; sources=[]
    for side,ver in [("old",ep["version"]),("reconstructed",ep["reference_endpoint"])]:
        if side=="reconstructed":
            require(apply(subject,ref,before,after)==delta,"transition digest")
        client=root/side
        features=["std"] if cid=="A-075" else []
        body='[package]\nname="normal-check"\nversion="0.1.0"\nedition="2021"\n[dependencies]\n'
        body+=name+' = {path="../subject", default-features=false, features='+json.dumps(features)+'}\n'
        paths={name:(subject,ver,features,["conquer-util"] if cid=="A-075" else []),
               "normal-check":(client,"0.1.0",[],[name])}
        pins={name:before if side=="old" else after}
        if cid=="A-075":
            body+='[patch.crates-io]\nconquer-util = {path="../dep"}\n'
            paths["conquer-util"]=(root/"dep","0.3.0",["back-off"],[])
            pins["conquer-util"]=inventory(root/"dep")
        prior.put(client/"Cargo.toml",body.encode())
        prior.put(client/"src/main.rs",code)
        row,used=program(client,paths,pins,env,cid,role,side,
                         idx[cid,role,"old" if side=="old" else "reference"],delta)
        rows.append(row)
        sources.append(used[name])
    touched={x[0] for x in changes}
    covered=touched.intersection(sources[1])
    require(covered,"no changed compiler input")
    delta["changed_compiler_inputs"]=len(covered)
    return rows,delta


def fresh():
    old=prior.validate()
    eps=prior.endpoints()
    dep,proof=prior.archived_packages(prior.MATERIAL,eps)
    require(proof==old["originals"],"originals mismatch")
    idx={(x["a_id"],x["role"],x["side"]):x for x in old["rows"]}
    results=[]
    with TemporaryDirectory(prefix="maintenance-") as t:
        root=Path(t).resolve()
        env={k:os.environ[k] for k in ("PATH","HOME","RUSTUP_HOME") if k in os.environ}
        env.update(TMPDIR=str(root),RUSTUP_TOOLCHAIN="nightly",CARGO_HOME=str(root/"cargo"),
                   CARGO_NET_OFFLINE="true",RUSTFLAGS="",MIRIFLAGS="-Zmiri-tree-borrows",RUSTUP_NO_UPDATE_CHECK="1")
        tools={cmd[0] if len(cmd)==2 else "miri":prior.command(cmd,root,env).stdout.strip() for cmd in
               [["cargo","-V"],["rustc","-vV"],["cargo","miri","--version"]]}
        require(tools==old["tools"],"wrong toolchain")
        deltas={}
        for cid in IDS:
            for role in prior.ROLES:
                rows,delta=run_pair(root/cid/role,eps[cid],role,dep,env,idx)
                require(deltas.setdefault(cid,delta)==delta,"change depends on client")
                results.extend(rows)
                print(cid,role,"matched old and reconstructed releases",flush=True)
    return dict(scope="release_transition_only",tools=tools,profile="dev",features_as_p52=True,
                seed="default",offline=True,miriflags=env["MIRIFLAGS"],rows=results,changes=deltas,
                target_runs=0,model_patch_runs=0,approvals=0)


def normalized(d):
    copy=json.loads(raw(d))
    for row in copy["rows"]:
        for step in row["phases"]:step.pop("elapsed_ms")
    return copy


if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument("--create",action="store_true")
    args=args.parse_args()
    first=fresh()
    second=fresh()
    require(normalized(first)==normalized(second),"second build differs")
    if args.create:
        with BINDINGS.open("xb") as f:
            f.write(raw([first,second]))
    else:
        require(normalized(first)==normalized(json.loads(BINDINGS.read_bytes())[0]),"snapshot changed")
    print("Repeated release checks match.")
