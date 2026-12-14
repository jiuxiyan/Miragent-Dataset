"""P5.4: re-evaluate only the 121 P4 registry gaps. No build, test or network."""
import argparse
from collections import Counter, defaultdict, deque
import csv
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import re
import subprocess
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
EX = HERE.parents[2]
EV = EX.parent
ROOT = EV.parent
BASE = EX / "p4/projects"
TARGET = "aarch64-apple-darwin"
PINS = {
    BASE / "audit.py": "efc04d18015cd6c984cdf976549779ebec5e9b58068c4c6edd7bc7f22449e6fd",
    BASE / "dependencies.csv": "d7ce8597ee475160e2bea172283ee9f8e6362da214b70ae00662e39068ae162e",
    BASE / "views.csv": "983a320ce55db7576f067c16b1ffc5fb2bde0afeebea9b608a099877a1403715",
    EV / "data/endpoints.csv": "3a176ec829a8d0058382536123f491536f3ce87cc88691cbad47545b685ede33",
    EV / "data/recovered/project-views.csv": "b4e78d971065970f96e22572b1f597c219fd956499193cfd0e2c3f63c156662f",
}


def check(condition, why):
    if not condition:
        raise ValueError(why)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False)+"\n").encode()


for p, digest in PINS.items():
    check(not p.is_symlink() and sha(p.read_bytes()) == digest, "input drift: "+p.name)
spec = importlib.util.spec_from_file_location("p4_registry", BASE / "audit.py")
p4 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p4)


def index_key(name):
    check(re.fullmatch(r"[A-Za-z0-9_-]+", name), "invalid registry package")
    n = name.lower()
    prefix = str(len(n)) if len(n) <= 2 else "3/"+n[0] if len(n)==3 else n[:2]+"/"+n[2:4]
    return prefix+"/"+n


def read_sparse(index, package):
    f=index/".cache"/index_key(package["crate"])
    if not f.is_file():
        return None, "absent"
    check(not f.is_symlink() and f.stat().st_size < 30000000, "index file")
    parts=f.read_bytes().split(b"\0")
    found=[json.loads(line) for line in parts if line.startswith(b'{')
           and json.loads(line).get("vers")==package["version"]]
    if not found:
        return None, "version_absent"
    check(len(found)==1 and found[0]["cksum"]==package["sha256"]
          and found[0]["name"]==package["crate"], "registry index mismatch")
    return found[0], "indexed"


def archive_catalog(registry, cache, private):
    """Account for every P4 pin, including the gaps. No filename-only matches."""
    archives, origins, locations = {}, {}, defaultdict(list)
    def accept(h, b, src):
        check(sha(b)==h,"wrong package hash")
        p = registry[h]
        p4.manifest(b,p["crate"],p["version"])
        archives[h] = b
        origins[h] = src

    for h,p in registry.items():
        f=cache/(p["crate"]+"-"+p["version"]+".crate")
        o=private/"objects"/h[:2]/h
        for candidate,src in ((f,"local_cache"), (o,"recovered_object")):
            if candidate.is_file():
                check(not candidate.is_symlink() and candidate.stat().st_size<50000000,"archive size")
                accept(h,candidate.read_bytes(),src)
                break
    check(sha(p4.INV.read_bytes())==p4.INV_SHA,"inventory checksum")
    with p4.INV.open(encoding="utf-8-sig",newline="") as stream:
        visited=set()
        for row in csv.DictReader(stream):
            h=row["sha256"]
            if h not in registry or h in archives or h in visited:
                continue
            parts=row["recovered_path"].split("::")
            if len(parts)==3:
                volume,outer,inner=parts
                locations[volume,outer].append((h,inner))
                visited.add(h)
    for (volume,outer),matches in sorted(locations.items()):
        check(p4.SAFE.fullmatch(volume) and volume.startswith("Miragent-Recovered-"),"material ID")
        with zipfile.ZipFile(p4.MAT/"materials"/volume) as vol:
            check(vol.getinfo(outer).file_size<650000000,"outer size")
            with zipfile.ZipFile(io.BytesIO(vol.read(outer))) as z:
                for h,member in matches:
                    check(z.getinfo(member).file_size<50000000,"member size")
                    accept(h,z.read(member),"recovered_inventory")
    known={h:r["origin"] for h,r in registry.items() if r["origin"]!="missing"}
    check(all(h in archives for h in known),"missing previously verified package")
    return archives, origins


def blocked_views(private, registry):
    ids={v["view_sha256"]:v for v in p4.rows(EV/"data/recovered/project-views.csv")}
    endpoints={c["a_id"]:c for c in p4.rows(EV/"data/endpoints.csv")}
    result=[]
    for v in p4.rows(BASE/"views.csv"):
        if int(v["missing"])==0:
            continue
        cid=v["a_id"]
        src=ids[v["view_sha256"]]
        check(all(v[k]==src[k] for k in ("a_id","binding","layout")), "historical view")
        raw=p4.blob(private, src["manifest_sha256"])
        lock=p4.blob(private, src["lock_sha256"])
        pkgs=p4.toml(lock)["package"]
        check(all(p["source"]==p4.REGISTRY and (p["name"],p["version"])==
                  (registry[p["checksum"]]["crate"],registry[p["checksum"]]["version"])
                  for p in pkgs if p.get("source")), "registry foreign pin")
        pins={p["checksum"] for p in pkgs if p.get("source")}
        check(pins=={h for h,r in registry.items() if v["view_sha256"][:12]
                      in r["view_prefixes"].split("|")},"foreign view")
        holes={h for h in pins if registry[h]["origin"]=="missing"}
        check(len(holes)==int(v["missing"]),"gap count")
        case=endpoints[cid]
        own=[p for p in pkgs if not p.get("source") and p["name"]==case["crate"]]
        check(len(own)==1 and own[0]["version"]==v["locked_version"], "locked subject")
        release=p4.releases(case)
        side="old" if v["locked_version"]==case["version"] else "reference"
        check(v["locked_version"]==case["version" if side=="old" else "reference_endpoint"],
              "unexpected version")
        if v["binding"] in ("old","reference"):
            check(side==v["binding"],"endpoint drift")
        subject=raw if v["layout"]=="inline" else release[side]
        result.append(dict(v=v,src=src,raw=raw,lock=lock,pkgs=pkgs,subject=subject,
                           pins=pins,holes=holes,name=case["crate"],root=own[0]))
    check(len(result)==18 and len({r["v"]["a_id"] for r in result})==8,"scope")
    return result


def target_select(expr,cfg):
    """Tri-valued matching; unsupported predicate syntax remains unresolved."""
    if not expr:
        return True
    if not expr.startswith("cfg("):
        return expr==TARGET if re.fullmatch("[a-zA-Z0-9_-]+",expr) else None
    def parse(s):
        s=s.strip()
        m=re.fullmatch(r"(all|any|not|cfg)\((.*)\)",s)
        if m:
            op,arg=m.groups()
            parts=[]
            depth=0
            start=0
            for j,c in enumerate(arg):
                if c=="(":
                    depth+=1
                if c==")":
                    depth-=1
                if not depth and c==",":
                    parts.append(arg[start:j])
                    start=j+1
            if depth:
                return None
            if arg[start:].strip():
                parts.append(arg[start:])
            values=[parse(t) for t in parts]
            if op=="all":
                return False if False in values else None if None in values else True
            if op=="any":
                return True if True in values else None if None in values else False
            if len(values)!=1 or values[0] is None:
                return None
            return (not values[0]) if op=="not" else values[0]
        s=re.sub(r"\s*=\s*", "=",s)
        if s in cfg or s=="true":
            return True
        if s in ("windows","unix","false") or re.fullmatch('target_[a-z_]+="[^"]*"',s):
            return False
        return None
    return parse(expr)


def enabled_root(doc, view):
    """Only the subject's own declared features. Weak foo?/bar does not enable foo."""
    queue=deque(n for n in view["features"].split("|") if n)
    if view["default_features"]=="1":
        queue.append("default")
    seen=set()
    active=set()
    while queue:
        n=queue.popleft()
        if n in seen:
            continue
        seen.add(n)
        if n.startswith("dep:"):
            active.add(n[4:])
        elif "/" in n:
            dep=n.split("/")[0]
            if not dep.endswith("?"):
                active.add(dep)
        elif n in doc.get("features",{}):
            queue.extend(doc["features"][n])
        elif n!="default":
            active.add(n)
    return active


def root_rules(doc,view):
    edges=defaultdict(list)
    active=enabled_root(doc,view)
    for target,block in [(None,doc)]+list(doc.get("target",{}).items()):
        for key,kind in (("dependencies","normal"),("dev-dependencies","dev"),
                         ("build-dependencies","build")):
            for alias,opt in block.get(key,{}).items():
                opt=opt if isinstance(opt,dict) else {}
                name=opt.get("package",alias)
                optional=bool(opt.get("optional") and alias not in active)
                edges[name].append(dict(kind=kind,target=target,optional=optional))
    return edges


def graph_edges(pkg,sparse,subject,cfg,base):
    """Mark unresolved features and manifests; only classify what the lock actually links."""
    root=pkg==subject
    if root:
        rules=base
    else:
        row=sparse[pkg["checksum"]]
        rules=defaultdict(list)
        if row:
            for rec in row["deps"]:
                if rec["kind"]!="dev":
                    rules[rec.get("package") or rec["name"]].append(rec)
    for dep in pkg.get("dependencies",[]):
        pieces=dep.split()
        key=pieces[0]
        for rule in rules.get(key) or [None]:
            hints=set()
            if rule is None:
                hints.add("unknown")
            else:
                if rule["kind"]=="dev":
                    hints.add("dev")
                if rule["kind"]=="build":
                    hints.add("build")
                selected=target_select(rule["target"],cfg)
                if selected is False:
                    hints.add("foreign_target")
                if selected is None:
                    hints.add("unknown")
                if rule["optional"]:
                    hints.add("other_feature" if root else "unknown")
            yield key, pieces[1] if len(pieces)>1 else None, frozenset(hints)


def category(tags):
    if "dev" in tags: return "dev"
    if "other_feature" in tags: return "other_feature"
    if "foreign_target" in tags: return "foreign_target"
    if "unknown" in tags: return "unresolved"
    return "build" if "build" in tags else "normal"


PRIORITY=["normal","build","unresolved","other_feature","dev","foreign_target"]


def paths(item,sparse,cfg):
    # Shortest representative per route classification, preserving alternative classes.
    root=item["root"]
    base=root_rules(p4.toml(item["subject"]),item["v"])
    children=defaultdict(list)
    for pkg in item["pkgs"]:
        if pkg.get("source"):
            children[pkg["name"]].append(pkg)
    queue=deque([(root,frozenset(),(root["name"],))])
    seen=set()
    out=defaultdict(dict)
    while queue:
        node,flags,path=queue.popleft()
        if node.get("checksum") in item["holes"]:
            out[node["checksum"]].setdefault(category(flags),path)
        for name,version,tags in graph_edges(node,sparse,root,cfg,base):
            ns=[p for p in children[name] if not version or version==p["version"]]
            check(len(ns)==1, "ambiguous lock edge")
            nxt=ns[0]
            state=(nxt["checksum"],flags|tags)
            if state not in seen:
                seen.add(state)
                queue.append((nxt,state[1],path+(name+"@"+nxt["version"],)))
    check(set(out)==item["holes"],"unreachable missing dependency")
    return out


def inspect_view(item,registry,index,archives,tools,temp_root):
    v=item["v"]
    proof=dict(a_id=v["a_id"],binding=v["binding"],view=v["view_sha256"][:12],
               p4=v["metadata"],lock_sha256=item["src"]["lock_sha256"],
               locked_version=v["locked_version"],active_registry_packages="",active_pins_digest="",
               root_target_features="",metadata_code="",tree_code="",lock_unchanged="",result="")
    if v["metadata"]!="registry_missing":
        proof["result"]="not_run_"+v["metadata"]
        return proof
    check(v["layout"]=="direct" and v["binding"] in ("old","reference"),"out of scope")
    doc=p4.toml(item["raw"])
    d=doc["dependencies"][item["name"]]
    path=d.pop("path")
    check(p4.clean_manifest(doc) and p4.clean_manifest(p4.toml(item["subject"])),"unsafe manifest")
    d["path"]="../subject"
    replacement,n=re.subn(r'(\bpath\s*=\s*)"'+re.escape(path)+'"',r'\1"../subject"',
                           item["raw"].decode("utf-8-sig"))
    check(n==1 and p4.toml(replacement.encode())==doc,"unexpected edit")
    with tempfile.TemporaryDirectory(dir=temp_root) as tmp:
        base=Path(tmp).resolve()
        check(not any((p/".cargo"/name).exists() for p in base.parents
                      for name in ("config","config.toml")), "external configuration")
        cwd=base/"project"
        home=base/"home"
        ix=home/"registry/index"/index.name
        ix.mkdir(parents=True)
        conf=(index/"config.json").read_bytes()
        check(json.loads(conf).get("dl")=="https://static.crates.io/crates","unexpected registry")
        (ix/"config.json").write_bytes(conf)
        for h in sorted(item["pins"]):
            p=registry[h]
            f=Path(".cache")/index_key(p["crate"])
            if (index/f).is_file():
                (ix/f).parent.mkdir(parents=True,exist_ok=True)
                (ix/f).write_bytes((index/f).read_bytes())
            if h in archives:
                f=home/"registry/cache"/index.name/(p["crate"]+"-"+p["version"]+".crate")
                f.parent.mkdir(parents=True,exist_ok=True)
                f.write_bytes(archives[h])
        p4.place_manifest(cwd,replacement.encode())
        p4.place_manifest(base/"subject",item["subject"])
        (cwd/"Cargo.lock").write_bytes(item["lock"])
        env={"PATH":str(tools)+":/usr/bin:/bin","HOME":str(base),"CARGO_HOME":str(home),
             "CARGO_NET_OFFLINE":"true","RUSTC":str(tools/"rustc")}
        def run(cmd):
            res=subprocess.run([str(tools/"cargo"),*cmd,"--locked","--offline"],
                               env=env,cwd=cwd,capture_output=True,timeout=45)
            check((cwd/"Cargo.lock").read_bytes()==item["lock"],"lock drift")
            return res
        a=run(["metadata","--format-version","1","--filter-platform",TARGET])
        b=run(["tree","--target",TARGET,"--edges","normal,build","--prefix","none","--format","{p}"])
        proof.update(metadata_code=a.returncode,tree_code=b.returncode,lock_unchanged="yes")
        if a.returncode or b.returncode:
            message=a.stderr.decode(errors="replace")
            if "failed to select a version" in message:
                proof["result"]="locked_version_absent"
            elif "no matching package" in message:
                proof["result"]="package_not_found"
            elif "offline" in message and "failed to download" in message:
                proof["result"]="package_bytes_absent"
            else:
                proof["result"]="review_failure"
            return proof
        graph=json.loads(a.stdout)
        packages={p["id"]:p for p in graph["packages"]}
        nodes={p["id"]:p for p in graph["resolve"]["nodes"]}
        root=graph["resolve"]["root"]
        subjects=[k for k in nodes[root]["dependencies"] if packages[k]["name"]==item["name"]]
        check(len(subjects)==1,"ambiguous target")
        sub=packages[subjects[0]]
        check(sub["version"]==v["locked_version"] and sub["source"] is None and
              Path(sub["manifest_path"])==base/"subject/Cargo.toml","wrong target")
        check(Path(packages[root]["manifest_path"])==cwd/"Cargo.toml","wrong root")
        check(set(nodes)==set(packages) and
              {p["id"] for p in packages.values() if p["source"] is None}=={root,sub["id"]},
              "wrong graph membership")
        locked={(registry[h]["crate"],registry[h]["version"]):h for h in item["pins"]}
        active=[]
        for p in packages.values():
            if p["source"] is None:
                continue
            key=(p["name"],p["version"])
            h=locked[key]
            check(p["source"]==p4.REGISTRY and h in archives,"unbound dependency")
            actual=Path(p["manifest_path"])
            expected=home/"registry/src"/index.name/(p["name"]+"-"+p["version"])/"Cargo.toml"
            check(actual==expected and actual.read_bytes()==p4.manifest(archives[h],*key),
                  "registry manifest drift")
            active.append(h)
        check(not set(active)&item["holes"],"newly recovered active pin; refresh review")
        tree={tuple(line.split()[:2]) for line in b.stdout.decode().splitlines()}
        check(tree=={(p["name"],"v"+p["version"]) for p in packages.values()},"tree/metadata disagreement")
        proof.update(result="filtered_metadata_matched",active_registry_packages=len(active),
                     active_pins_digest=sha(encoded(sorted(active))),
                     root_target_features="|".join(sorted(nodes[sub["id"]]["features"])))
        return proof


def run(private,cargo,tools):
    registry={r["sha256"]:r for r in p4.rows(BASE/"dependencies.csv")}
    holes={h for h,p in registry.items() if p["origin"]=="missing"}
    check(len(registry)==299 and len(holes)==121,"P4 registry inventory")
    items=blocked_views(private,registry)
    candidates=list((cargo/"registry/index").glob("index.crates.io-*"))
    check(len(candidates)==1,"expected exactly one local crates.io sparse index")
    index=candidates[0]
    cache=cargo/"registry/cache"/index.name
    sparse={}
    states={}
    for h,p in registry.items():
        sparse[h],states[h]=read_sparse(index,p)
    archives,origins=archive_catalog(registry,cache,private)
    check(not holes.intersection(archives), "newly recovered P4 pin, refresh review")
    temp_root=private/"p54-deps"
    temp_root.mkdir(mode=0o700,exist_ok=True)
    check(not temp_root.is_symlink(),"temporary directory")
    def trusted(cmd):
        return subprocess.check_output([str(tools/cmd[0]),*cmd[1:]],cwd=temp_root,
                   env={"PATH":str(tools)+":/usr/bin:/bin","CARGO_NET_OFFLINE":"true"},text=True).strip()
    cfg=set(trusted(["rustc","--print","cfg","--target",TARGET]).splitlines())
    check('target_os="macos"' in cfg and 'target_arch="aarch64"' in cfg,"wrong target")
    proofs=[]
    allpaths=[]
    for item in items:
        v=item["v"]
        proof=inspect_view(item,registry,index,archives,tools,temp_root)
        proofs.append(proof)
        paths_here=paths(item,sparse,cfg)
        for h,options in sorted(paths_here.items()):
            key=min(options,key=PRIORITY.index)
            p=registry[h]
            allpaths.append(dict(a_id=v["a_id"],binding=v["binding"],view=proof["view"],
                      crate=p["crate"],version=p["version"],sha256=h,
                      route=key,other_routes="|".join(sorted(t for t in options if t!=key)),
                      filtered_not_selected=int(proof["result"]=="filtered_metadata_matched"),
                      chain=" > ".join(options[key])))
    return results(proofs,allpaths,registry,holes,states,origins,trusted(["cargo","-V"]),
                   trusted(["rustc","-V"]),sha(encoded(sorted(cfg))))


# Prioritize complete usable endpoint pairs, then single endpoints, then
# views whose identity or inline adaptation has an additional blocker.
ORDER=["A-060","A-094","A-066","A-032","A-053","A-059","A-069","A-067"]
ACTIONS={
    "A-060":("两端均因 anyhow 1.0.105 索引版本缺失而受阻。它是可选依赖，默认特性不直接启用。",
             "先恢复对应版本的真实索引并复验原锁，若实际需要发行包再补齐。单独审查构建脚本。"),
    "A-094":("两端共缺 pin-utils 0.1.1，旧端另缺 futures-core 与 futures-task 0.3.30。",
             "先补 pin-utils 的索引与原包，复核参考端。旧端再按原锁补另外两包。"),
    "A-066":("两端各缺 5 项，共用 3 项，合计 7 项。两个宏包版本分开。",
             "先补 aliasable 及两个版本的 ouroboros_macro 的索引和原包，核对宏的间接依赖与各端锁。"),
    "A-032":("只有旧端，21 个缺项中 3 个仅有不匹配本机目标的已知路径。",
             "先补 dahl-partition 索引及直接依赖，再核对传递特性并独立追溯参考工程。"),
    "A-053":("旧端和变体各 3 个内联视图。zero 直接需要，另 3 项仅通过 compression 关联。",
             "核对内联清单变化及历史特性。先补 zero，按实际特性决定是否需要压缩依赖。"),
    "A-059":("两端均有根包名称冲突。parking_lot 0.11.2 只见于 5.0.0 一侧，hermit-abi 为跨平台分支。",
             "先恢复根包与原锁的一致归属，再核对 parking_lot 的版本与平台条件。"),
    "A-069":("单个旧端内联视图缺 82 项。55 项仅经开发依赖，18 项经额外特性，9 项有普通路径。",
             "先核对内联清单、需保留的测试和特性。按普通路径补 9 项，再核验启用的开发与平台分支。"),
    "A-067":("macOS arm64 上原锁与指定特性两端图均解析到预期目标，各选 8 个注册表包。两项缺包均未进入本次图。",
             "在已核平台单独复核实际工作树与日志副作用。完整锁及跨平台材料仍缺两项。"),
}


def sort_key(h, paths_by_pin, registry, states):
    relevant=paths_by_pin[h]
    rank=min(ORDER.index(x["a_id"]) for x in relevant)
    pkg=registry[h]
    phase=0 if pkg["crate"]=="pin-utils" else 1
    return (rank,phase,min(PRIORITY.index(x["route"]) for x in relevant),
            -len({x["a_id"] for x in relevant}),-len(relevant),states[h]=="indexed",pkg["crate"],pkg["version"])


def results(proofs,allpaths,registry,holes,states,origins,cargo,rustc,cfg_sha):
    by_pin=defaultdict(list)
    for path in allpaths:
        by_pin[path["sha256"]].append(path)
    check(set(by_pin)==holes and len(allpaths)==150,"pin coverage")
    check(len({x["view"] for x in proofs})==18,"view collision")
    packages=[]
    for h in sorted(holes,key=lambda h:sort_key(h,by_pin,registry,states)):
        rows=by_pin[h]
        p=registry[h]
        affected=sorted({x["a_id"] for x in rows})
        check("|".join(affected)==p["cases"], "case assignment")
        check("|".join(sorted(r["view"] for r in rows))==p["view_prefixes"], "view ownership")
        route=min({x["route"] for x in rows},key=PRIORITY.index)
        packages.append(dict(rank=len(packages)+1,crate=p["crate"],version=p["version"],sha256=h,
                             cases=p["cases"],views=len(rows),route=route,index=states[h],
                             selected_graph_omits=int(all(r["filtered_not_selected"] for r in rows))))
    cases=[]
    for i in ORDER:
        views=[p for p in proofs if p["a_id"]==i]
        count=Counter(p["result"] for p in views)
        if count["filtered_metadata_matched"]==len(views):
            check({p["binding"] for p in views}=={"old","reference"},"incomplete pair")
            status="both_matched"
        elif any(p["metadata_code"]!="" for p in views):
            status="registry_blocked"
        else:
            status="identity_or_inline_review"
        pins=defaultdict(list)
        for x in allpaths:
            if x["a_id"]==i:
                pins[x["sha256"]].append(x["route"])
        categories=Counter(min(k,key=PRIORITY.index) for k in pins.values())
        primary=sum(categories[k] for k in ("normal","build"))
        missing_index=sum(states[h]!="indexed" for h in pins)
        cases.append(dict(a_id=i,finding=ACTIONS[i][0],next_step=ACTIONS[i][1],missing_pins=len(pins),
                     filtered_status=status,views=len(views),index_gaps=missing_index,
                     normal_or_build=primary,unresolved=categories["unresolved"],
                     dev=categories["dev"],other_feature=categories["other_feature"],
                     foreign_target=categories["foreign_target"]))
    check({k["a_id"] for k in cases if k["filtered_status"]=="both_matched"}=={"A-067"},"result change")
    check(Counter(x["result"] for x in proofs)=={
        "filtered_metadata_matched":2,"package_not_found":3,"locked_version_absent":4,
        "not_run_inline_review":4,"not_run_variant":3,"not_run_name_conflict":2},"view change")
    check(all(x["active_registry_packages"]==8 for x in proofs if x["a_id"]=="A-067"),"graph drift")
    check(Counter(x["route"] for x in packages)=={
        "normal":29,"dev":55,"other_feature":21,"foreign_target":5,"unresolved":11},"route drift")
    summary=dict(target=TARGET,tools=dict(cargo=cargo,rustc=rustc),target_cfg_sha256=cfg_sha,
                 scoped_cases=len(cases),views=len(proofs),paths=len(allpaths),
                 filtered_metadata_views=sum(x["metadata_code"]!="" for x in proofs),
                 filtered_metadata_pairs=[x["a_id"] for x in cases if x["filtered_status"]=="both_matched"],
                 pins=len(registry),archive_origins=dict(Counter(origins.values())),missing=len(holes),
                 recovered_new=len(holes.intersection(origins)),index_for_missing=dict(Counter(states[h] for h in holes)),
                 pin_scope=Counter(r["route"] for r in packages),results=Counter(r["result"] for r in proofs),
                 shared_pins=sum("|" in p["cases"] for p in packages),
                 new_builds=0,executed_samples=0,approvals=0)
    return {"summary.json":encoded(summary),"cases.csv":p4.table(cases),
            "supplement.csv":p4.table(packages),"paths.csv":p4.table(allpaths),"views.csv":p4.table(proofs)}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private",type=Path,default=ROOT.parent/"Miragent-A120-private")
    parser.add_argument("--cache",type=Path,default=Path.home()/".cargo")
    parser.add_argument("--toolchain",type=Path,default=Path.home()/".rustup/toolchains/nightly-aarch64-apple-darwin/bin")
    parser.add_argument("--write",action="store_true")
    args=parser.parse_args()
    artifacts=run(args.private.resolve(),args.cache.resolve(),args.toolchain.resolve())
    for name,b in artifacts.items():
        f=HERE/name
        if args.write:
            f.write_bytes(b)
        else:
            check(f.read_bytes()==b, name+" differs from the saved report")
    print("121 registry gaps. 18 views. A-067 passed both filtered graph checks. No builds.")
