"""P5.2: verify pinned, ordinary Rust clients only. No historical executable or target is loaded."""
from pathlib import Path
from collections import Counter
import argparse
import csv
import io
import json
import os
import subprocess
import sys
import tarfile
import tempfile
import time
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
EV = HERE.parents[3]
REPO = EV.parent
sys.path.insert(0,str(EV))
from reference_controls import unpack, ENDPOINTS, ENDPOINT_SHA
from stage import require, sha, put, tomllib

DEP = "conquer-util-0.3.0"
DEP_SHA = "e763eef8846b13b380f37dfecda401770b0ca4e56e95170237bd7c25c7db3582"
ART = {"A-075":("ART-0173","2b568375600f7b258242d0b0df5ece94cb92cd2fde070f4bd1603378467140cd"),
       "A-119":("ART-0172","3ec130b50f192e555b6ccbca16d28ebe2f9f9de8769fd67ace4cd7235f96909c")}
PINS = {
    "A-075":("d6d450e0d42fb7d523f23d6af088b483a2f7b6c1810c0dc4275bf447d5238d02",
             "fa9025d409772df429232e230b4eab3e2ea2cfd3cfdb484ac3f981f05dc98b03"),
    "A-119":("97143f9dc8b1a666133c8693f1c13435a4abf6b7288fb491982352aa321e3030",
             "3660f92dc18b95779ed95a0f25e6ccdc53f19d6beddcd53d6890e5ffd9375e45")}
PUBLIC = {"A-075":"init=1;reads=11,11,11;owned=11","A-119":"words=4;bytes=16;roundtrips=4"}
SAVED = HERE/"receipts.json"
PRIV = REPO.parent/"Miragent-A120-private/p52-compile"
MATERIAL = REPO/"Miragent-Recovered-All-Materials"
ROLES = ("legal_control","private_regression")
SIDES = ("old","reference")
COMMANDS = (("metadata",["cargo","metadata","--format-version","1"]),
            ("check",["cargo","check","--message-format=json"]),
            ("miri",["cargo","miri","run","--quiet"]))


def raw(o):
    return (json.dumps(o,sort_keys=True,indent=2,ensure_ascii=False)+"\n").encode()


def one(values):
    seq=list(values)
    require(len(seq)==1,"ambiguous artifact")
    return seq[0]


def pin(path,digest):
    require(not path.is_symlink() and path.is_file(),"missing file")
    value=path.read_bytes()
    require(sha(value)==digest,"file identity")
    return value


def endpoints():
    b=pin(ENDPOINTS,ENDPOINT_SHA)
    return {r["a_id"]:r for r in csv.DictReader(io.StringIO(b.decode())) if r["a_id"] in PINS}


def archived_packages(material, eps):
    """Cross-check every file of the recovered releases and local dependency."""
    idx=pin(material/"inventory-and-report/Miragent-Recovery-Archive-Index.csv",
            "24f083d11b8824dbfae876872dc5229a775381befa9f8d69ebf7eefd1f9e1f6a")
    names=list(csv.DictReader(io.StringIO(idx.decode("utf-8-sig"))))
    zpath=material/"materials/Miragent-Recovered-Evaluator-Evidence-part15.zip"
    receipt={}
    dep=None
    with ZipFile(zpath) as z:
        for i,(aid,h) in ART.items():
            rec=one(r for r in names if r["artifact_id"]==aid)
            require(rec["delivery_volume"]==zpath.name,"volume")
            original=z.read(rec["delivery_member"])
            require(sha(original)==h==rec["sha256"],"archive")
            ep=eps[i]
            with ZipFile(io.BytesIO(original)) as pack:
                listing=pack.namelist()
                require(len(set(listing))==len(listing),"duplicate member")
                releases={ep["crate"]+"-"+ep[v]:ep[s] for v,s in
                          [("version","source_sha256"),("reference_endpoint","reference_sha256")]}
                if i=="A-075":
                    releases[DEP]=DEP_SHA
                matched={}
                for label,digest in releases.items():
                    b=pack.read(one(p for p in listing if p.endswith("/"+label+".crate")))
                    require(sha(b)==digest,"changed original release")
                    if label==DEP:
                        dep=b
                    with tarfile.open(fileobj=io.BytesIO(b),mode="r:gz") as t:
                        count=0
                        for f in t:
                            require(f.isfile() and f.name.startswith(label+"/"),"release shape")
                            expected=t.extractfile(f).read()
                            paths=[p for p in listing if p.endswith("/"+f.name)]
                            require(len(paths)==(1 if i=="A-075" else 2) and all(
                                pack.read(p)==expected for p in paths),"release copy drift")
                            count+=1
                    matched[label]=dict(archive_sha256=digest,files=count,copies=len(paths))
                project_count=0
                alt=0
                for name in listing:
                    if not name.endswith("/Cargo.toml"):
                        continue
                    cfg=tomllib.loads(pack.read(name).decode())
                    subj=cfg.get("dependencies",{}).get(ep["crate"])
                    if not subj:
                        continue
                    require(subj["default-features"] is False,"default features")
                    if i=="A-075":
                        require(subj.get("features")==["std"] and Path(cfg["patch"]["crates-io"]
                                ["conquer-util"]["path"]).name==DEP,"patched dependency")
                    else:
                        alt+=int(bool(subj.get("features")))
                    project_count+=1
                require((project_count,alt)==((6,0) if i=="A-075" else (5,1)),"project count")
                receipt[i]=dict(matched=matched,historical_projects=project_count,optional_projects=alt)
    return dep,receipt


def tree(folder):
    files=sorted(p for p in folder.rglob("*") if p.is_file())
    require(all(not p.is_symlink() for p in files),"unexpected link")
    return sha(raw({p.relative_to(folder).as_posix():sha(p.read_bytes()) for p in files}))


def check_graph(doc, paths):
    packages=doc["packages"]
    require(len(packages)==len(paths) and {x["name"] for x in packages}==set(paths),"package set")
    ids={p["id"]:p["name"] for p in packages}
    checked={}
    for p in packages:
        name=p["name"]
        folder,version,features,children=paths[name]
        require(p["source"] is None and p["version"]==version
                and Path(p["manifest_path"]).resolve()==folder/"Cargo.toml","package path")
        require(not any(set(t["kind"])&{"proc-macro","custom-build"} for t in p["targets"]),"build hook")
        node=one(n for n in doc["resolve"]["nodes"] if n["id"]==p["id"])
        require(set(node["features"])==set(features) and {ids[i] for i in node["dependencies"]}==set(children),
                "resolved features or dependency edge")
        checked[name]=dict(version=version,features=sorted(features),dependencies=sorted(children))
    return checked


def command(args,client,env):
    res=subprocess.run(args,cwd=client,env=env,text=True,timeout=120,capture_output=True)
    require(res.returncode==0,"offline command failed: "+args[1])
    return res


def observe(root,ep,side,role,dep,env):
    cid=ep["a_id"]
    old=side=="old"
    name=ep["crate"]
    ver=ep["version" if old else "reference_endpoint"]
    archive=ep["source_sha256" if old else "reference_sha256"]
    path=REPO/"Miragent-A120/cases"/cid/"source" if old else REPO/"reference"
    subject=root/"subject"
    unpack(path/f"{name}-{ver}.crate",archive,subject)
    code=pin((HERE if role==ROLES[0] else PRIV)/(cid+".rs"),PINS[cid][ROLES.index(role)])
    require(code.startswith(b"#![forbid(unsafe_code)]"),"client")
    client=root/"client"
    body='[package]\nname="normal-check"\nversion="0.1.0"\nedition="2021"\n[dependencies]\n'
    paths={"normal-check":(client,"0.1.0",[],[name])}
    features=["std"] if cid=="A-075" else []
    body+=name+' = {path="../subject", default-features=false, features='+json.dumps(features)+'}\n'
    paths[name]=(subject,ver,features,["conquer-util"] if cid=="A-075" else [])
    if cid=="A-075":
        put(root/(DEP+".crate"),dep)
        unpack(root/(DEP+".crate"),DEP_SHA,root/"dep")
        body+='[patch.crates-io]\nconquer-util = {path="../dep"}\n'
        paths["conquer-util"]=(root/"dep","0.3.0",["back-off"],[])
    put(client/"Cargo.toml",body.encode())
    put(client/"src/main.rs",code)
    trees={k:tree(v[0]) for k,v in paths.items() if k!="normal-check"}
    command(["cargo","generate-lockfile","--offline"],client,env)
    lock=(client/"Cargo.lock").read_bytes()
    phases=[]
    expected=PUBLIC[cid] if role==ROLES[0] else "pass"
    for phase,args in COMMANDS:
        t=time.monotonic()
        result=command(args+["--offline","--locked"],client,env)
        phases.append(dict(stage=phase,code=result.returncode,
                           elapsed_ms=round(1000*(time.monotonic()-t)),
                           warnings=result.stderr.count("warning:")))
        if phase=="metadata":
            active=check_graph(json.loads(result.stdout),paths)
        elif phase=="check":
            msgs=[json.loads(x) for x in result.stdout.splitlines()]
            artifacts=[x for x in msgs if x["reason"]=="compiler-artifact"]
            require(len(artifacts)==len(paths),"compiler artifacts")
            for pkg,(folder,*_) in paths.items():
                m=one(x for x in artifacts if Path(x["manifest_path"]).resolve()==folder/"Cargo.toml")
                require(not m["fresh"] and Path(m["target"]["src_path"]).resolve()==folder/"src"/(
                    "main.rs" if pkg=="normal-check" else "lib.rs"),"compiler input")
            phases[-1]["warnings"]+=sum(x["reason"]=="compiler-message" and x["message"]["level"]=="warning" for x in msgs)
        else:
            require(result.stdout==expected+"\n","unexpected client result")
    require(all(tree(paths[k][0])==v for k,v in trees.items()) and (client/"src/main.rs").read_bytes()==code and
            (client/"Cargo.lock").read_bytes()==lock and (client/"Cargo.toml").read_bytes()==body.encode(),"workspace drift")
    return dict(a_id=cid,side=side,role=role,version=ver,archive_sha256=archive,trees=trees,
                manifest_sha256=sha(body.encode()),lock_sha256=sha(lock),client_sha256=sha(code),
                active=active,matched=True,phases=phases)


def fresh(material):
    eps=endpoints()
    dep,receipt=archived_packages(material,eps)
    with tempfile.TemporaryDirectory() as tmp:
        base=Path(tmp).resolve()
        env={k:os.environ[k] for k in ("PATH","HOME","RUSTUP_HOME") if k in os.environ}
        env.update(TMPDIR=str(base),RUSTUP_TOOLCHAIN="nightly",CARGO_HOME=str(base/"cargo"),
                   CARGO_NET_OFFLINE="true",RUSTFLAGS="",MIRIFLAGS="-Zmiri-tree-borrows")
        versions={cmd[0] if len(cmd)==2 else "miri":command(cmd,base,env).stdout.strip() for cmd in
                  [["cargo","-V"],["rustc","-vV"],["cargo","miri","--version"]]}
        require("4f14395c37" in versions["rustc"] and "4f14395c37" in versions["miri"],"toolchain")
        rows=[]
        for i,ep in sorted(eps.items()):
            for role in ROLES:
                for side in SIDES:
                    rows.append(observe(base/i/role/side,ep,side,role,dep,env))
                    print(i,role,side,"matched",flush=True)
    return dict(rows=rows,originals=receipt,tools=versions,profile="dev",seed="default",
                cargo_offline=True,miriflags=env["MIRIFLAGS"],target_runs=0,decision="hold")


def verify(observations):
    eps=endpoints()
    require(observations["profile"]=="dev" and observations["seed"]=="default" and
            observations["cargo_offline"] is True and observations["miriflags"]=="-Zmiri-tree-borrows"
            and observations["target_runs"]==0 and observations["decision"]=="hold","scope")
    seen=[]
    linked={}
    for row in observations["rows"]:
        i,side,role=(row[k] for k in ("a_id","side","role"))
        ep=eps[i]
        seen.append((i,side,role))
        dep=ep["crate"]
        ver=ep["version" if side=="old" else "reference_endpoint"]
        h=ep["source_sha256" if side=="old" else "reference_sha256"]
        require(row["client_sha256"]==PINS[i][ROLES.index(role)] and row["archive_sha256"]==h and
                row["version"]==ver and row["matched"] is True,"endpoint binding")
        expected={"normal-check":("0.1.0",[],[dep]),dep:(ver,[],[])}
        if i=="A-075":
            expected.update({dep:(ver,["std"],["conquer-util"]),"conquer-util":("0.3.0",["back-off"],[])})
        require({k:(v["version"],v["features"],v["dependencies"]) for k,v in row["active"].items()}==expected,
                "active dependency")
        require(set(row["trees"])==set(expected)-{"normal-check"},"source set")
        for k,digest in row["trees"].items():
            key=(k,expected[k][0])
            require(linked.setdefault(key,digest)==digest,"inconsistent source tree")
        require([p["stage"] for p in row["phases"]]==[k for k,_ in COMMANDS] and
                all(p["code"]==0 and p["elapsed_ms"]>=0 and p["warnings"]>=0 for p in row["phases"]),"stage")
    require(Counter(seen)==Counter((i,s,r) for i in eps for s in SIDES for r in ROLES),"coverage")


def normalized(doc):
    verify(doc)
    obj=json.loads(raw(doc))
    for r in obj["rows"]:
        for p in r["phases"]:
            del p["elapsed_ms"]
    return obj


def validate(material=None):
    doc=json.loads(pin(SAVED,"a225fd7a80e7dbac327a6442fa5574cc5717847c42096837fe7bd6dd2ea591cf"))
    verify(doc)
    for i,pins in PINS.items():
        pin(HERE/(i+".rs"),pins[0])
    if material:
        dep,comparisons=archived_packages(material,endpoints())
        require(comparisons==doc["originals"] and sha(dep)==DEP_SHA,"archive provenance")
    return doc


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--materials",type=Path)
    parser.add_argument("--repeat",action="store_true",help="also require evaluator-only clients")
    args=parser.parse_args()
    doc=validate(args.materials)
    if args.repeat:
        require(normalized(doc)==normalized(fresh(args.materials or MATERIAL)),"repeat difference")
    print("8 normal endpoints verified. No target, patch, or admission.")
