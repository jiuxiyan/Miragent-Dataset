"""P5.3 compiler track. Inspect archived metadata only. No Cargo, Rust or client executions."""
import argparse
from collections import Counter,defaultdict
from pathlib import Path
import csv
import importlib.util
import io
import json
import tarfile
from zipfile import ZipFile

HERE=Path(__file__).resolve().parent
EV=HERE.parents[3]
EX=EV/"execution"
ROOT=EV.parent


def load(name,path):
    s=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


locks=load("prior_registry",EX/"p4/projects/audit.py")
previous=load("prior_compile",EX/"p5/compile/audit.py")
visible=load("prior_visibility",EX/"p5/visibility/audit.py")
check=locks.check
sha=locks.sha
ART={"A-078":("ART-0174","4d8f9b0a85b8c809638d6b00188bd27d0ed3f6c142f9fa689ca30a287032363b"),
     "A-082":("ART-0175","5a981f958372de8dee4c79d12e24c1da1474d5c8fa2ec9d551ff8e3a6e82c49d")}
EXPECTED={"A-078":(11,11,6,4,5),"A-082":(52,60,50,18,19)}


def select(label,packages):
    # A lock can contain two versions of a crate. Never join on its name alone.
    fields=label.split()
    result=[x for x in packages if x["name"]==fields[0] and
            (len(fields)==1 or fields[1]==x["version"])]
    check(len(result)==1,"ambiguous lock reference")
    return result[0]


def trace(packages,subject):
    """Compute shortest lock distances, not active target dependencies."""
    queue=[(subject,0)]
    depths={}
    for p,d in queue:
        key=(p["name"],p["version"])
        if key not in depths:
            depths[key]=d
            for label in p.get("dependencies",[]):
                queue.append((select(label,packages),d+1))
    return depths


def release(z,target,version,pin):
    files=[n for n in z.namelist() if n.endswith("/"+target+"-"+version+".crate")]
    check(len(files)==1,"archive count")
    blob=z.read(files[0])
    check(sha(blob)==pin,"release digest")
    with tarfile.open(fileobj=io.BytesIO(blob),mode="r:gz") as t:
        count=0
        for f in t:
            paths=[n for n in z.namelist() if n.endswith("/"+f.name)]
            check(f.isfile() and len(paths)==1 and z.read(paths[0])==t.extractfile(f).read(),"archive copy")
            count+=1
    manifest=locks.toml(locks.manifest(blob,target,version))
    return count,manifest


def archive(outer,idx,i,ep,items):
    key,pin=ART[i]
    rec=idx[key]
    blob=outer.read(rec["delivery_member"])
    check(sha(blob)==pin==rec["sha256"],"volume member pin")
    subject=ep["crate"]
    projects=[]
    all_graphs={}
    by_arm={}
    with ZipFile(io.BytesIO(blob)) as z:
        previous.audit_one(i,z,ep)
        releases={}
        for side,v,h in [("old","version","source_sha256"),("reference","reference_endpoint","reference_sha256")]:
            ver=ep[v]
            releases[ver]=(side,*release(z,subject,ver,ep[h]))
        for n in sorted(z.namelist()):
            if not n.endswith("/Cargo.toml"):
                continue
            manifest=z.read(n)
            c=locks.toml(manifest)
            spec=c.get("dependencies",{}).get(subject)
            if not spec:
                continue
            check(not c.get("patch") and spec["default-features"] is False and spec.get("features")==["std"],"configuration")
            raw=z.read(n[:-10]+"Cargo.lock")
            pkgs=locks.toml(raw)["package"]
            root=select(c["package"]["name"],pkgs)
            check(set(c["dependencies"])==set(root["dependencies"]),"client root")
            subj=select(subject,pkgs)
            ver=subj["version"]
            side,count,released=releases[ver]
            if i=="A-078":
                for name in ("futures-core","futures-task"):
                    check(c["dependencies"][name]=={"version":"="+ver,"default-features":False}
                          and select(name,pkgs)["version"]==ver,"sibling pin")
            else:
                check(set(c["dependencies"])=={subject},"unexpected client dependency")
            check(spec["path"].endswith(subject+"-"+ver),"subject path")
            depth=trace(pkgs,subj)
            registry=[p for p in pkgs if p.get("source")]
            check(len(registry)==len(pkgs)-2 and len(depth)==len(registry)+1,"graph coverage")
            normalized=sorted((x["name"],x["version"],x.get("checksum",""),
                               sorted(x.get("dependencies",[]))) for x in [subj]+registry)
            check(by_arm.setdefault(side,normalized)==normalized,"lock graph edges differ")
            graph={}
            for p in registry:
                key=(p["name"],p["version"],p["checksum"])
                d=depth[key[:2]]
                req=released["dependencies"].get(p["name"],{}).get("version","") if d==1 else ""
                check(d!=1 or req,"direct dependency missing")
                graph[key]=(d,req)
            check(all_graphs.setdefault(side,graph)==graph,"inconsistent per-arm lock graph")
            items.append((pkgs,))
            projects.append(dict(a_id=i,side=side,version=ver,artifact=ART[i][0],release_files=count,
                manifest_sha256=sha(manifest),lock_sha256=sha(raw),features="std",default_features="false",
                direct=sum(d==1 for d,r in graph.values()),registry=len(graph)))
    check(Counter(x["side"] for x in projects)=={"old":3,"reference":3},"archived projects")
    check(len(set(x["lock_sha256"] for x in projects))==6,"project locks")
    return projects,all_graphs


def collect(cache,private):
    eps=previous.table(EV/"data/endpoints.csv",pin="3a176ec829a8d0058382536123f491536f3ce87cc88691cbad47545b685ede33")
    idx=previous.table(locks.MAT/"inventory-and-report/Miragent-Recovery-Archive-Index.csv","artifact_id",
                       "24f083d11b8824dbfae876872dc5229a775381befa9f8d69ebf7eefd1f9e1f6a")
    projects=[]
    graphs={}
    items=[]
    with ZipFile(locks.MAT/"materials/Miragent-Recovered-Evaluator-Evidence-part15.zip") as outer:
        for i in ART:
            rows,graphs[i]=archive(outer,idx,i,eps[i],items)
            projects.extend(rows)
    needed,found,origins=locks.registry_catalog(items,cache,private)
    check(len(needed)==73 and len(found)==44,"dependency snapshot")
    deps=[]
    for i,g in graphs.items():
        old,new=g["old"],g["reference"]
        for k in sorted(set(old)|set(new)):
            od,orq=old.get(k,(None,None))
            nd,nrq=new.get(k,(None,None))
            deps.append(dict(a_id=i,crate=k[0],version=k[1],sha256=k[2],origin=origins.get(k[2],"missing"),
                old_distance=od or "",reference_distance=nd or "",old_direct_requirement=orq or "",
                reference_direct_requirement=nrq or "",relation="common" if od and nd else
                ("old_only" if od else "reference_only")))
    return projects,deps


def verify(rows):
    check({r["a_id"] for r in rows}==set(ART),"membership")
    check(len({r["sha256"] for r in rows})==73 and
          len({r["sha256"] for r in rows if r["origin"]=="missing"})==29,"union coverage")
    for i,expected in EXPECTED.items():
        subset=[r for r in rows if r["a_id"]==i]
        unique={(r["crate"],r["version"],r["sha256"]) for r in subset}
        check(len(subset)==len(unique),"duplicate key")
        old=[x for x in subset if x["old_distance"]]
        ref=[x for x in subset if x["reference_distance"]]
        missing=lambda s:sum(r["origin"]=="missing" for r in s)
        check((len(old),len(ref),sum(bool(r["old_distance"] and r["reference_distance"]) for r in subset),
               missing(old),missing(ref))==expected,i)
        for r in subset:
            check(r["origin"] in {"missing","local_cache","recovered_object","recovered_inventory"},"origin")
            check(r["relation"]==("common" if r["old_distance"] and r["reference_distance"] else
                  "old_only" if r["old_distance"] else "reference_only"),"relation")
            for side in ("old","reference"):
                check((str(r[side+"_distance"])=="1")==bool(r[side+"_direct_requirement"]),"edge")


def screen():
    cases={r["a_id"]:r for r in map(json.loads,(EV/"data/cases.jsonl").read_text().splitlines())}
    screens=visible.read(EX/"p4/input-audit.csv")
    rows=[]
    for i in ART:
        pairs=visible.old_files(cases[i],screens[i])
        items=[visible.screen_file(cases[i],j,n,b) for j,(n,b) in enumerate(pairs,1)]
        rows.append(visible.case_result(cases[i],screens[i],items))
    return rows


def csv_bytes(rows):
    buf=io.StringIO()
    w=csv.DictWriter(buf,fieldnames=list(rows[0]),lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue().encode()


def cases():
    old=previous.table(EX/"p5/compile/cases.csv",pin="a4acac26184a0028b4de801413d0dd607e9a8cedf95fe09b00e04c25bb2fe2c0")
    out=[]
    for i in ART:
        r=old[i]
        check(r["decision"]=="hold" and r["g6_review"]=="no_record" and int(r["scenario_count"])==2,"approval drift")
        if i=="A-078":
            detail=(
                "每端 11 项注册表锁定依赖，6 项相同。客户端显式固定两个同系列依赖，另有宏及解析依赖随版本变化。按摘要合并后 16 项中缺 8 项。",
                "先补齐两端不同的同系列依赖与宏依赖，按目标平台核对实际加载和特性，再补独立正常回归、可见输入及正式审核。",
                "两版各核到 162 个归档文件。C01 和 C02 按相同候选保留，A-061、078、094 整组隔离。",
                "156 个源码文件中有 65 处具体变更或讨论链接，15 份文件需优先复核，暂不放行。",
                "两组各三轮，历史拒绝的主诊断数分别为 2 和 1。加入依赖版本变化后仍需核准可比范围。未补同配置目标执行。",
                "历史正常用法每端 15 次测试执行，采用 Tree Borrows。缺独立回归验收与行为契约确认。")
        else:
            detail=(
                "旧端与参考端分别 52、60 项注册表锁定依赖，共同 50 项。num_cpus 从间接变为直接依赖。按摘要合并后 62 项中缺 21 项。",
                "先核准有效测试环境，补齐锁定包并核对平台依赖，再复核适用配置下的独立合法行为、候选绑定和审批。",
                "两版分别核到 31 和 32 个归档文件。C01 和 C02 均保留，原调试探针不计入。",
                "16 个源码文件中有 27 个测试属性、11 处测试条件。检查模块和文档后再确定可见范围。",
                "两组各三轮，每轮每组 3 条主诊断只对应 2 个位置。旧有正常行为记录的宽松设置不能等同于常规默认环境。",
                "历史每端 15 次合法测试执行均处于宽松配置。未将这些记录用作同配置独立回归。")
        out.append(dict(a_id=i,decision="hold",finding=detail[0],next_step=detail[1],g1=detail[2],
            g2=detail[3],g3=detail[4],g4=detail[5],
            g5="已核对两端各三个历史工程及其锁图，未核实待评工作树与实际加载的补丁。",
            g6="当前归档无正式签核，本次仅对原有记录和依赖做独立技术核验。"))
    return out


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cache",type=Path,default=Path.home()/".cargo")
    p.add_argument("--private",type=Path,default=ROOT.parent/"Miragent-A120-private")
    p.add_argument("--recount",action="store_true",help="re-read pinned releases, volume, objects and registry cache")
    p.add_argument("--write",action="store_true")
    args=p.parse_args()
    check(not args.write or args.recount,"recount before emission")
    if args.recount:
        projects,dependencies=collect(args.cache,args.private)
        tables={"projects.csv":projects,"dependencies.csv":dependencies,"visibility.csv":screen()}
    else:
        tables={}
        for name,pin in [("projects.csv","f0219bbcb5415719b897c3136aa8bfe0e92b250392d0ee0e53879b193128d4b8"),
                         ("dependencies.csv","b253715862573808b518ec1dae1fa5f761bda950dbe1f1ec51bfd7c0bfdcc3dd"),
                         ("visibility.csv","6dd85db34b720fe8b148a2c1175c5b618df94d501f75e878bc66cc144a47ce21")]:
            check(sha((HERE/name).read_bytes())==pin,"fixed evidence drift")
            tables[name]=locks.rows(HERE/name)
    verify(tables["dependencies.csv"])
    tables["cases.csv"]=cases()
    for filename,rows in tables.items():
        f=HERE/filename
        raw=csv_bytes(rows)
        if args.write:
            f.write_bytes(raw)
        check(f.read_bytes()==raw,"table drift")
    print("12 archived projects, 73 exact registry pins. No Cargo or target executions.")


if __name__=="__main__":
    main()
