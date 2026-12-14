"""Offline manifest audit for B06–B12. Never runs a build, sample or test.

Only TOML metadata is given to Cargo. Empty discovery files in a temporary
directory cannot reproduce an original executable. A metadata match is only
a consistency check between a release declaration and a historical lock.
"""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import posixpath
import re
import subprocess
import tarfile
import tempfile
import zipfile
from collections import Counter, defaultdict

try:
    import tomllib
except ImportError:
    import tomli as tomllib

HERE = Path(__file__).resolve().parent
EV = HERE.parents[2]
ROOT = EV.parent
DATA = EV / "data"
MAT = ROOT / "Miragent-Recovered-All-Materials"
INV = MAT / "inventory-and-report/Miragent-Recovery-Inventory.csv"
INV_SHA = "5954b8e67fb00b12a3877879c93645f4821992d7becf793b87ddc658041ce206"
BATCHES = {f"B{i:02}": n for i, n in enumerate((7, 5, 6, 4, 6, 3, 6), 6)}
HEX = re.compile("[0-9a-f]{64}")
SAFE = re.compile("[A-Za-z0-9_.+-]+")
REGISTRY = "registry+https://github.com/rust-lang/crates.io-index"


def check(ok, label):
    if not ok:
        raise ValueError(label)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def toml(b):
    return tomllib.loads(b.decode("utf-8-sig"))


def blob(private, h):
    check(HEX.fullmatch(h), "invalid digest")
    file = private / "objects" / h[:2] / h
    check(not file.is_symlink() and file.stat().st_size < 4_000_000, "unexpected metadata size")
    data = file.read_bytes()
    check(sha(data) == h, "metadata hash mismatch")
    return data


def manifest(data, name, version):
    """Only inspect the release Cargo.toml. Never extract package source."""
    check(SAFE.fullmatch(name) and SAFE.fullmatch(version), "invalid package")
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
        path = name + "-" + version + "/Cargo.toml"
        items = [x for x in tar if x.name == path]
        check(len(items) == 1 and items[0].isfile() and items[0].size < 2_000_000, "missing manifest")
        raw = tar.extractfile(items[0]).read()
    pkg = toml(raw)["package"]
    check((pkg["name"],pkg["version"]) == (name,version), "release name/version mismatch")
    return raw


def releases(c):
    result = {}
    for side, version, digest in (("old","version","source_sha256"),
                                  ("reference","reference_endpoint","reference_sha256")):
        name = c["crate"] + "-" + c[version] + ".crate"
        check(SAFE.fullmatch(name), "release filename")
        parent = ROOT/"Miragent-A120"/"cases"/c["a_id"]/"source" if side=="old" else ROOT/"reference"
        archive = (parent/name).read_bytes()
        check(sha(archive) == c[digest], "unexpected release bytes")
        result[side] = manifest(archive,c["crate"],c[version])
    return result


def source_proof(project, members, name, dep_path, release):
    # Never read a historical path. Absolute locations are suffix hints only.
    if project["layout"] == "inline":
        return "inline_equal" if project["manifest_sha256"] == sha(release) else "inline_changed"
    if not dep_path:
        return "no_path"
    exact, hints = set(), set()
    for inst in project["instances"]:
        aid = inst["artifact_id"]
        p = posixpath.normpath(posixpath.join(inst["root"],dep_path,"Cargo.toml"))
        if not (p.startswith(("/","../")) or "\\" in p) and (aid,p) in members:
            exact.add(members[aid,p])
        suffix = "/" + PurePosixPath(dep_path).name + "/Cargo.toml"
        hints.update(h for (a,n),h in members.items() if a == aid and ("/"+n).endswith(suffix))
    if exact:
        return "path_equal" if exact == {sha(release)} else "path_changed"
    if hints:
        return "suffix_equal" if hints == {sha(release)} else "suffix_uncertain"
    return "not_located"


def metadata_records(private):
    cases = [r for r in rows(EV/"execution/cases.csv") if r["批次"] in BATCHES]
    check(Counter(t["批次"] for t in cases) == BATCHES and len({r['a_id'] for r in cases})==37, "batches")
    endpoints = {x["a_id"]:x for x in rows(DATA/"endpoints.csv")}
    views = {x["view_sha256"]:x for x in rows(DATA/"recovered/project-views.csv")}
    items = []
    for row in cases:
        aid = row["a_id"]
        c = endpoints[aid]
        rec = json.loads((private / "cases" / aid / "index.json").read_bytes())
        check(rec["case_id"] == row["case_id"] == c["case_id"] and
              row["旧版"] == c["version"] and row["crate"] == c["crate"] and
              all(rec[k] == c[k] for k in ("source_sha256","reference_sha256")), "case identity")
        rel = releases(c)
        members = {(r["artifact_id"],r["member"]):r["sha256"] for r in rec["members"]
                   if r["member"].split("/")[-1] in ("Cargo.toml","Cargo.lock")}
        found = {v["view_sha256"] for v in rec["projects"]}
        check(found == {k for k,v in views.items() if v["a_id"]==aid}
              and len(found)==len(rec["projects"]), "view inventory")
        for v in rec["projects"]:
            public = views[v["view_sha256"]]
            check(all((v[k] or "") == public[k] for k in ("a_id","manifest_sha256","lock_sha256",
                  "binding","layout","lock_state")), "manifest inventory")
            raw = blob(private,v["manifest_sha256"])
            lock = blob(private,v["lock_sha256"]) if v["lock_sha256"] else b""
            doc = toml(raw)
            pkgs = toml(lock).get("package",[])
            for loc in v["instances"]:
                for fn,h in (("Cargo.toml",v["manifest_sha256"]),("Cargo.lock",v["lock_sha256"])):
                    if h:
                        check(members.get((loc["artifact_id"],str(PurePosixPath(loc["root"])/fn)))==h,
                              "disconnected manifest or lock")
            items.append((row,c,rel,members,v,raw,doc,lock,pkgs))
    return items


def registry_catalog(items, cargo_home, private):
    """Validate exact registry bytes. Never use crate names as evidence of identity."""
    needed = {}
    for *_,pkgs in items:
        for p in pkgs:
            if not p.get("source"):
                continue
            h = p["checksum"]
            pair = p["name"],p["version"]
            check(HEX.fullmatch(h) and p["source"]==REGISTRY and all(SAFE.fullmatch(t) for t in pair)
                  and needed.setdefault(h,pair)==pair, "unexpected registry entry")
    locations, manifests, origins = {}, {}, {}
    def accept(h, b, origin):
        check(sha(b)==h, "dependency digest mismatch")
        manifests[h] = manifest(b,*needed[h])
        origins[h] = origin
    for h,(name,version) in needed.items():
        for f in sorted((cargo_home/"registry/cache").glob("index.crates.io-*/"+name+"-"+version+".crate")):
            if f.is_file() and not f.is_symlink() and sha(f.read_bytes()) == h:
                accept(h,f.read_bytes(),"local_cache")
                break
        p = private / "objects" / h[:2] / h
        if h not in manifests and p.is_file():
            accept(h,p.read_bytes(),"recovered_object")
    check(sha(INV.read_bytes()) == INV_SHA, "inventory identity")
    with INV.open(encoding="utf-8-sig",newline="") as f:
        for m in csv.DictReader(f):
            h=m["sha256"]
            if h not in needed or h in manifests or not m["file_name"].endswith(".crate"):
                continue
            parts=m["recovered_path"].split("::")
            if len(parts)==3:
                locations.setdefault(h,tuple(parts))
    # Batch reads by archive. Only registry artifacts with the exact lock hash qualify.
    grouped = defaultdict(list)
    for h,(volume,orig,n) in locations.items():
        grouped[volume,orig].append((h,n))
    for (vol,orig),matches in sorted(grouped.items()):
        check(SAFE.fullmatch(vol) and vol.startswith("Miragent-Recovered-"), "volume")
        with zipfile.ZipFile(MAT/"materials"/vol) as outer:
            check(outer.getinfo(orig).file_size <= 650_000_000, "archive limit")
            with zipfile.ZipFile(io.BytesIO(outer.read(orig))) as inner:
                for h,n in matches:
                    check(inner.getinfo(n).file_size<=50_000_000, "crate limit")
                    accept(h,inner.read(n),"recovered_inventory")
    return needed, manifests, origins


def clean_manifest(doc):
    """No code, user Cargo configuration, source trees or external paths."""
    if set(doc) & {"patch","replace"} or doc.get("workspace"):
        return False
    for block in [doc, *doc.get("target",{}).values()]:
        for typ in ("dependencies","build-dependencies","dev-dependencies",
                    "build_dependencies","dev_dependencies"):
            for dep in block.get(typ,{}).values():
                if isinstance(dep,dict) and set(dep) & {"git","path","workspace","registry"}:
                    return False
    targets=[doc.get("lib",{}),doc["package"]]
    for typ in ("bin","example","test","bench"):
        targets.extend(doc.get(typ,[]))
    for spec in targets:
        for key in ("build","path","workspace"):
            value=spec.get(key)
            if isinstance(value,str) and (PurePosixPath(value).is_absolute() or
                   ".." in PurePosixPath(value).parts or "\\" in value or key=="workspace"):
                return False
    return True


def place_manifest(folder, raw, checksum=None):
    folder.mkdir(parents=True)
    (folder/"Cargo.toml").write_bytes(raw)
    # A zero-byte file permits discovery of a missing implicit target. It is
    # never compiled, and is not advertised as a member of any source package.
    (folder/"src").mkdir()
    (folder/"src/lib.rs").touch()
    if checksum:
        (folder/".cargo-checksum.json").write_text(json.dumps(
            {"package":checksum,"files":{"Cargo.toml":sha(raw)}}),encoding="utf8")


def probe(toolchain, crate, raw, lock, target_doc, pkgs, manifests):
    """Query Cargo's resolver on a restricted projection of the lock graph."""
    root_doc=toml(raw)
    dep=root_doc["dependencies"].get(crate)
    if not isinstance(dep,dict) or not dep.get("path"):
        return "no_direct_path"
    old=dep["path"]
    del dep["path"]
    if not clean_manifest(root_doc) or not clean_manifest(toml(target_doc)):
        return "configuration_review"
    dep["path"]="../subject"
    edited,n=re.subn(r'(\bpath\s*=\s*)"' + re.escape(old) + '"',
                     r'\1"../subject"',raw.decode("utf-8-sig"))
    if n!=1 or tomllib.loads(edited)!=root_doc:
        return "path_review"
    with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
        base=Path(tmp).resolve()
        check(not any((p/".cargo"/cfg).exists() for p in base.parents
                      for cfg in ("config","config.toml")), "outside Cargo configuration")
        cwd=base/"root"
        home=base/"home"
        home.mkdir()
        place_manifest(cwd,edited.encode())
        place_manifest(base/"subject",target_doc)
        (cwd/"Cargo.lock").write_bytes(lock)
        (base/"registry").mkdir()
        (home/"config.toml").write_text('[source.crates-io]\nreplace-with="metadata"\n'
            '[source.metadata]\ndirectory='+json.dumps(str(base/"registry"))+'\n')
        for p in pkgs:
            if p.get("source"):
                h=p["checksum"]
                if not clean_manifest(toml(manifests[h])):
                    return "registry_configuration_review"
                place_manifest(base/"registry"/(p["name"]+"-"+p["version"]),manifests[h],h)
        result=subprocess.run([str(toolchain/"cargo"),"metadata","--format-version","1",
                               "--offline","--locked"],env={"PATH":str(toolchain)+":/usr/bin:/bin",
                               "HOME":str(base),"CARGO_HOME":str(home),"CARGO_NET_OFFLINE":"true",
                               "RUSTC":str(toolchain/"rustc")},cwd=cwd,capture_output=True,timeout=45)
        check((cwd/"Cargo.lock").read_bytes()==lock,"lock changed")
        if result.returncode:
            err=result.stderr.decode(errors="replace")
            for token,value in (("lock file","lock_review"),("lockfile","lock_review"),
                                ("no matching package","incomplete_graph"),("feature","feature_review"),
                                ("failed to parse manifest","manifest_review")):
                if token in err:
                    return value
            return "metadata_rejected"
        graph=json.loads(result.stdout)
        packages={p["id"]:p for p in graph["packages"]}
        resolve=graph["resolve"]
        owner=next(p for p in resolve["nodes"] if p["id"]==resolve["root"])
        selected=[packages[x] for x in owner["dependencies"] if packages[x]["name"]==crate]
        check(len(selected)==1 and selected[0]["version"]==toml(target_doc)["package"]["version"]
              and selected[0]["source"] is None and Path(selected[0]["manifest_path"])==base/"subject/Cargo.toml",
              "wrong graph endpoint")
        check({(p["name"],p["version"]) for p in packages.values()}==
              {(p["name"],p["version"]) for p in pkgs},"unexpected graph")
        return "metadata_matched"


def audit_view(item, manifests, origins, toolchain):
    row,c,rel,members,v,raw,doc,lock,pkgs=item
    crate=c["crate"]
    binding=v["binding"]
    side=binding
    if binding in ("ambiguous","unresolved","old_hint"):
        side={"A-059":"name_conflict","A-081":"local_patch","A-115":"lock_missing"}[c["a_id"]]
    dep=doc.get("dependencies",{}).get(crate,{})
    dep={"version":dep} if isinstance(dep,str) else dep
    patches=doc.get("patch",{}).get("crates-io",{})
    path=dep.get("path") or patches.get(crate,{}).get("path")
    targets=[p for p in pkgs if p["name"]==crate and not p.get("source")]
    version=targets[0]["version"] if len(targets)==1 else ""
    label="old" if version==c["version"] else "reference" if version==c["reference_endpoint"] else ""
    proof=source_proof(v,members,crate,path,rel[label]) if label else "unknown"
    owner=doc["package"]
    owners=[p for p in pkgs if (p["name"],p["version"])==(owner["name"],owner["version"])
            and not p.get("source")]
    linked=(len(owners)==1 and len(targets)==1 and
            (v["layout"]=="inline" or any(d.split()[0]==crate for d in owners[0].get("dependencies",[]))))
    if binding in ("old","reference"):
        check(linked and label==binding,"endpoint identity")
    registry={p["checksum"] for p in pkgs if p.get("source")}
    present={h for h in registry if h in manifests}
    absent=registry-present
    if not lock:
        status="lock_missing"
    elif binding not in ("old","reference"):
        status=side
    elif v["layout"]!="direct":
        status="inline_review"
    elif patches:
        status="local_patch"
    elif proof in ("path_changed","suffix_uncertain"):
        status="manifest_diff"
    elif absent:
        status="registry_missing"
    else:
        status=probe(toolchain,crate,raw,lock,rel[side],pkgs,manifests)
    return dict(batch=row["批次"],a_id=c["a_id"],view_sha256=v["view_sha256"],binding=binding,
                layout=v["layout"],locked_version=version,linked=int(linked),manifest_evidence=proof,
                features="|".join(sorted(dep.get("features",[]))),default_features=int(dep.get("default-features",True)),
                local_overrides="|".join(sorted(patches)),registry_pins=len(registry),
                cache=sum(origins[h]=="local_cache" for h in present),
                recovered=sum(origins[h]!="local_cache" for h in present),missing=len(absent),
                metadata=status)


def table(values):
    buffer=io.StringIO()
    w=csv.DictWriter(buffer,fieldnames=list(values[0]),lineterminator="\n")
    w.writeheader()
    w.writerows(values)
    return buffer.getvalue().encode()


def summary(items, views, origins):
    result=[]
    for aid in dict.fromkeys(v["a_id"] for v in views):
        rows_=[v for v in views if v["a_id"]==aid]
        case=next(t for t in items if t[1]["a_id"]==aid)
        row,c=case[:2]
        old=[v for v in rows_ if v["binding"]=="old"]
        ref=[v for v in rows_ if v["binding"]=="reference"]
        def ok(rows):
            return sum(v["metadata"]=="metadata_matched" for v in rows)
        pins={p["checksum"] for t in items if t[1]["a_id"]==aid for p in t[-1] if p.get("source")}
        evidence=Counter(v["metadata"] for v in rows_)
        pair=bool(old and ref and ok(old)==len(old) and ok(ref)==len(ref))
        if "name_conflict" in evidence:
            action="核对两端锁中的历史根包别名及更正来源，保留原锁。"
        elif "lock_missing" in evidence:
            action="追溯原锁及本地替换的发行版本，不能从目录名推断已解析。"
        elif "local_patch" in evidence:
            action="对照同一次归档的本地替换目录，逐一校验依赖清单和源码。"
        elif "inline_review" in evidence:
            action="比对内联测试清单与发布清单的差异，另核对库源码和独立参考工程。"
        elif "registry_missing" in evidence:
            action="按依赖表补齐缺失摘要对应的发行包，再复核锁的离线解析。"
        elif pair:
            action="核对历史工程与实际构建源码，再分别验收两端合法公开行为。"
        else:
            action="恢复参考工程及锁的独立归属，不能由参考版发行包替代。"
        note="；".join(f"{k}={n}" for k,n in sorted(evidence.items()))
        result.append(dict(batch=row["批次"],a_id=aid,crate=c["crate"],old=c["version"],
             reference=c["reference_endpoint"],split_group=row["split_group"],
             views=len(rows_),old_views=len(old),reference_views=len(ref),
             old_metadata=ok(old),reference_metadata=ok(ref),paired_metadata=int(pair),
             registry_pins=len(pins),missing=sum(h not in origins for h in pins),states=note,next_project=action))
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private",type=Path,default=ROOT.parent/"Miragent-A120-private")
    parser.add_argument("--cache",type=Path,default=Path.home()/".cargo")
    parser.add_argument("--toolchain",type=Path,default=Path.home()/".rustup/toolchains/nightly-aarch64-apple-darwin/bin")
    parser.add_argument("--write",action="store_true",help="write snapshot instead of comparing")
    args=parser.parse_args()
    tools=args.toolchain.resolve()
    items=metadata_records(args.private)
    needed,manifests,origins=registry_catalog(items,args.cache,args.private)
    views=[audit_view(t,manifests,origins,tools) for t in items]
    cases=summary(items,views,origins)
    check(len({t[4]["view_sha256"][:12] for t in items})==len(items),"short view collision")
    dependencies=[]
    for h,(name,version) in sorted(needed.items(),key=lambda x:x[1]):
        matches=[t for t in items if any(p.get("checksum")==h for p in t[-1])]
        labels=sorted({t[1]["a_id"] for t in matches})
        links=sorted(t[4]["view_sha256"][:12] for t in matches)
        dependencies.append(dict(crate=name,version=version,sha256=h,origin=origins.get(h,"missing"),
                                 cases="|".join(labels),view_prefixes="|".join(links)))
    report={"scoped_cases":len(cases),"views":len(views),"results":dict(Counter(v["metadata"] for v in views)),
            "registry_archives":dict(Counter(v["origin"] for v in dependencies)),
            "paired_cases":[v["a_id"] for v in cases if v["paired_metadata"]],
            "old_only_matched":[v["a_id"] for v in cases if v["old_metadata"] and not v["paired_metadata"]],
            "not_executed":["build","test","miri","target_replay","repair"],
            "cargo":subprocess.check_output([str(tools/"cargo"),"-V"],text=True,
                     cwd="/tmp",env={"PATH":"/usr/bin:/bin","CARGO_NET_OFFLINE":"true"}).strip()}
    outputs={"cases.csv":table(cases),"views.csv":table(views),"dependencies.csv":table(dependencies),
             "summary.json":(json.dumps(report,indent=2,sort_keys=True)+"\n").encode()}
    for name,content in outputs.items():
        if args.write:
            (HERE/name).write_bytes(content)
        else:
            check((HERE/name).read_bytes()==content,"snapshot differs: "+name)
    print(json.dumps(report,sort_keys=True))


if __name__=="__main__":
    main()
