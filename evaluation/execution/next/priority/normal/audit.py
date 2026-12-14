"""Recheck nine private legal regressions. No command execution and no private output."""
import argparse
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import tarfile

P = Path(__file__).resolve().parent
EX = P.parents[2]
E = EX.parent
ROOT = E.parent
IDS = ("A-007","A-019","A-029","A-076","A-020","A-065","A-068","A-073","A-117")
SIDES = ("old","reference")
KEYS = [(i,p,s) for i in IDS for p in (("dev","release") if i=="A-117" else ("dev",)) for s in SIDES]
SOURCES = {
    "data/endpoints.csv":"3a176ec829a8d0058382536123f491536f3ce87cc88691cbad47545b685ede33",
    "execution/p3/controls/receipts.jsonl":"db9f2760c600f56568431d4cdf833966b59f8b20b668a40f53a16de51ea89f71",
    "execution/p4/controls/receipts.json":"6118205380e32fc3db2bff4fa91fadfb69941534e38f84aebf0b749d70dfcc30",
    "execution/p5/lineage/assignments.csv":"04810d45a2e508ab5954b2375d54951789ae0aabe492e22495c1284fc53b03bd",
    "execution/p5/visibility/cases.csv":"dd88492db0b257a79d3f1f1a3418474293ac95cd0ddd6838d154b1c7c3997368",
    "execution/p3/bindings/runtime.csv":"7ae322286bdf5d493f72069dc162dbd6e546162c23ac7c2190161d70a5eb2086",
    "execution/p4/projects/views.csv":"983a320ce55db7576f067c16b1ffc5fb2bde0afeebea9b608a099877a1403715",
}
SNAPSHOT="571bd7febc4784d4832fc5a4021d47629b9ff545ee401165ff70ef8e95d796b5"


def ensure(test, msg):
    if not test:
        raise ValueError(msg)


def digest(b):
    return sha256(b).hexdigest()


def compact(obj):
    return json.dumps(obj, sort_keys=True, separators=(",",":")).encode()


def inputs():
    result={}
    for path,pin in SOURCES.items():
        b=(E/path).read_bytes()
        ensure(digest(b)==pin,"source drift "+path)
        name=path.split("/")[-1]
        if name.endswith(".csv"):
            result[name]=list(csv.DictReader(io.StringIO(b.decode("utf-8-sig"),newline="")))
        elif name.endswith(".jsonl"):
            result[name]=[json.loads(line) for line in b.splitlines()]
        else:
            result[name]=json.loads(b)
    return result


def key(x):
    return x["a_id"],x.get("profile","dev"),x["side"]


def index(table):
    data={r["a_id"]:r for r in table}
    ensure(len(data)==len(table),"repeated ID")
    return data


def whole_tree(root,c,side):
    ver,sha=("version","source_sha256") if side=="old" else ("reference_endpoint","reference_sha256")
    release=root/(c["crate"]+"-"+c[ver]+".crate")
    ensure(not release.is_symlink() and digest(release.read_bytes())==c[sha],"release mismatch")
    rows={}
    with tarfile.open(release,"r:gz") as f:
        for item in f:
            prefix,_,name=item.name.partition("/")
            ensure(item.isfile() and prefix==release.stem and name not in rows and name and
                   not set(name.split("/"))&{"",".",".."},"archive member")
            rows[name]=digest(f.extractfile(item).read())
    full=digest(compact([(n,rows[n]) for n in sorted(rows,key=Path)]))
    return rows,full


def project_sources(r,files):
    dep=r["depinfo_data"]
    def canonical(p):
        # The compiler reports the included document as src/../README.md.
        if p=="src/../README.md" and r["a_id"]=="A-068":
            return "README.md"
        ensure(not Path(p).is_absolute() and not set(p.split("/"))&{"",".",".."},"invalid dependency path")
        return p
    paths=[canonical(p) for p,h in dep]
    ensure(len(paths)==len(set(paths))==r["depinfo_files"] and "src/lib.rs" in paths and
           all(files.get(canonical(p))==v for p,v in dep) and digest(compact(dep))==r["depinfo_sha256"],
           "compiler dependency file mismatch")


def reduce_rows(folder,reference,src):
    """Compare both retained normal runs. Only report closed fields."""
    eps=index(src["endpoints.csv"])
    rows=[(folder/f"paired-{n}.jsonl").read_bytes().splitlines() for n in (1,2)]
    ensure(all(len(rr)==20 for rr in rows),"receipt count")
    public=[]
    for k,first,second in zip(KEYS,*rows):
        i,profile,side=k
        versions=[]
        runs=[]
        for raw in (first,second):
            r=json.loads(raw)
            ensure(key(r)==k and r["matched"] is True and r["target"]=="aarch64-apple-darwin"
                   and r["network"]=="offline" and r["seed"]=="default" and r["flags"]==[]
                   and r["toolchain"]==src["receipts.json"]["tools"],"private identity")
            ensure([p["stage"] for p in r["phases"]]==["metadata","check","miri"],"phase coverage")
            durations=[p.pop("duration_ms") for p in r["phases"]]
            for stage in r["phases"]:
                cmd=stage["command"]
                ensure("--offline" in cmd and "--locked" in cmd and
                       ("--release" in cmd)==(profile=="release" and stage["stage"]!="metadata") and
                       cmd[:2]==["cargo",stage["stage"]],"phase command")
            ensure(r["phases"][-1]["stdout"]==r["expected"] and r["expected"].strip(),"behavior")
            runs.append(dict(receipt_sha256=digest(raw),elapsed_ms=durations))
            versions.append(r)
        ensure(versions[0]==versions[1],"unexplained repeated-run difference")
        s=versions[0]
        ensure(digest((folder/(i+".rs")).read_bytes())==s["control_sha256"],"changed private client")
        root=ROOT/"Miragent-A120/cases"/i/"source" if side=="old" else reference
        members,tree=whole_tree(root,eps[i],side)
        ensure(tree==s["subject_sha256"],"actual worktree changed")
        project_sources(s,members)
        row={field:s[field] for field in ("scenario_id","a_id","case_id","side","version","profile","archive_sha256",
              "subject_sha256","control_sha256","manifest_sha256","lock_sha256","depinfo_files","depinfo_sha256",
              "active","matched")}
        row.update(runs=runs,normalized_sha256=digest(compact(s)),
                   exit_codes=[p["exit_code"] for p in s["phases"]],
                   warnings=[sum(line.startswith("warning:") for line in p["stderr"].splitlines()) for p in s["phases"]],
                   miri_output_sha256=digest(s["phases"][-1]["stdout"].encode()))
        public.append(row)
    return dict(schema=1,role="private_legal_regression",toolchain=src["receipts.json"]["tools"],
                target="aarch64-apple-darwin",flags=[],network="offline",seed="default",phase_order=["metadata","check","miri"],
                target_runs=0,approval="pending",rows=public)


def verify(obj,src,reference=None):
    eps=index(src["endpoints.csv"])
    app=index(src["assignments.csv"])
    visibility=index(src["cases.csv"])
    priors={key(x):x for x in src["receipts.jsonl"]+src["receipts.json"]["rows"] if x["a_id"] in IDS}
    ensure(obj["schema"]==1 and obj["role"]=="private_legal_regression" and obj["toolchain"]==src["receipts.json"]["tools"]
           and obj["target"]=="aarch64-apple-darwin" and obj["flags"]==[] and obj["network"]=="offline"
           and obj["seed"]=="default" and obj["phase_order"]==["metadata","check","miri"]
           and obj["target_runs"]==0 and obj["approval"]=="pending","release configuration")
    ensure([key(x) for x in obj["rows"]]==KEYS and set(priors)==set(KEYS),"coverage")
    clients={}
    raw=set()
    for x in obj["rows"]:
        i,profile,side=key(x)
        c=eps[i]
        prev=priors[key(x)]
        vi,hi=("version","source_sha256") if side=="old" else ("reference_endpoint","reference_sha256")
        ensure(c["case_id"]==x["case_id"] and c[vi]==x["version"] and c[hi]==x["archive_sha256"] and
               x["scenario_id"]==i+"-P53-REG" and app[i]["isolation_group"]==i and app[i]["track"]=="runtime"
               and visibility[i]["release"]=="held_for_review","subject identity")
        ensure(all(x[k]==prev[k] for k in ("manifest_sha256","lock_sha256","archive_sha256")),"work manifest or lock")
        ensure(x["control_sha256"]!=prev["control_sha256"] and
               clients.setdefault(i,x["control_sha256"])==x["control_sha256"],"new same-client identity")
        if "active" in prev:
            expected=prev["active"]
        else:
            expected={"paired-control":{"version":"0.0.0","features":[]},c["crate"]:{"version":c[vi],"features":prev["features"]}}
            if i=="A-029":
                expected["embedded-io"]={"version":"0.7.1","features":["alloc","std"]}
            ensure(x["subject_sha256"]==prev["subject_sha256"],"B06 subject drift")
        ensure(x["active"]==expected,"active dependency closure")
        if reference:
            root=ROOT/"Miragent-A120/cases"/i/"source" if side=="old" else reference
            members,tree=whole_tree(root,c,side)
            ensure(tree==x["subject_sha256"] and 0<x["depinfo_files"]<=len(members),"archive and stage mismatch")
        ensure(all(isinstance(val,str) and re.fullmatch("[0-9a-f]{64}",val) for k,val in x.items() if k.endswith("_sha256")),
               "malformed digest")
        ensure(type(x["depinfo_files"]) is int and x["depinfo_files"]>0 and x["matched"] is True and
               x["exit_codes"]==[0,0,0] and all(type(z) is int for z in x["exit_codes"]) and
               len(x["warnings"])==3 and all(type(z) is int and z>=0 for z in x["warnings"]),"stage failure")
        ensure(len(x["runs"])==2,"missing repeat")
        for run in x["runs"]:
            h=run["receipt_sha256"]
            ensure(re.fullmatch("[0-9a-f]{64}",h) and h not in raw and len(run["elapsed_ms"])==3 and
                   all(type(t) is int and t>=0 for t in run["elapsed_ms"]),"duplicate or invalid receipt")
            raw.add(h)
    ensure(len(set(clients.values()))==len(IDS),"client reuse")
    for x,y in zip(obj["rows"][::2],obj["rows"][1::2]):
        ensure(x["miri_output_sha256"]==y["miri_output_sha256"],"observables disagree")


def encode(obj):
    return (json.dumps(obj,ensure_ascii=False,indent=2,sort_keys=True)+"\n").encode()

NOTES={
    "A-007":("已增加独立正常解码及结果一致性检查。","确认正常解码与错误语义的界线，核验历史工程实际加载的两端源码。"),
    "A-019":("独立的正常顺序检查通过。","核准参考端目标拒绝的诊断归属与保留的正常调用范围。"),
    "A-029":("独立正常读写通过，新增行为未覆盖生成的常量数据。","核验原目录对应源码树和生成源的可见边界，另核准常量用法。"),
    "A-076":("新增单线程正常行为检查通过。","确认原目录归属、主诊断和并发行为的独立要求。"),
    "A-020":("正常行为一致。参考端启用默认特性，固定 bytemuck 1.2.0。","解释实际激活的特性差异对契约和目标诊断的影响。"),
    "A-065":("新增独立正常状态检查通过，限小端单线程。","核准架构范围，单独核对历史参考端编译拒绝。"),
    "A-068":("单线程正常行为一致。两端编译依赖均实际包含外引文档，未激活 loom。","核对外引文档的可见性、条件依赖版本、两次无编号诊断和并发范围。"),
    "A-073":("单线程正常检查通过，Miri 整数转指针警告仍在。","单列警告的影响与原锁缺口，再核准并发范围。"),
    "A-117":("两端两种配置均通过正常检查，解释执行未验证机器码优化。","保留历史配置间差异，补核锁来源及各配置适用的目标判据。"),
}


def table(rows):
    out=io.StringIO(newline="")
    w=csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return out.getvalue().encode("utf-8-sig")


def tables(payload,src):
    original=index(src["runtime.csv"])
    visibility=index(src["cases.csv"])
    entries=[]
    scenarios=[]
    for i in IDS:
        rows=[r for r in payload["rows"] if r["a_id"]==i]
        profiles=" ".join(sorted({r["profile"] for r in rows}))
        number=len(rows)//2
        references=sum(r["depinfo_files"] for r in rows)
        concern,work=NOTES[i]
        headline=f"新增私有正常回归 {number} 组，每组两端两轮一致。"+concern
        if i in original:
            h=original[i]
            g1="原工程 "+h["original_project_pairs"]+" 对，双端原锁齐备 "+h["pairs_with_both_original_locks"]+" 对。必过范围待审。"
        else:
            views=[r for r in src["views.csv"] if r["a_id"]==i]
            ensure(len(views)==2 and all(r["metadata"]=="metadata_matched" and
                   r["manifest_evidence"]=="suffix_equal" for r in views),"evidence grade")
            g1="双端工程元数据匹配，原路径只有目录后缀对应，须补实际源码绑定。"
        g2=visibility[i]["next_step"]
        g3="新增两端沿用既有正常对照的工作锁与清单，各在独立目录重跑。缺同条件目标复验。"
        g4="私有正常客户端与已有公开客户端摘要不同，两轮程序内断言通过，语义独立性与覆盖待审。"
        g5=f"每轮核对 {references} 条编译依赖文件引用和两端实际工作树，未验证候选补丁。"
        g6="已技术核验，未发现正式批准记录。"
        sid=i+"-P53-REG"
        entries.append(dict(a_id=i,decision="hold",finding=headline,next_step=work,
                            g1=g1,g2=g2,g3=g3,g4=g4,g5=g5,g6=g6,scenario_id=sid,profiles=profiles,
                            pairs=number,receipt_sha256=digest(compact(rows))))
        scenarios.append(dict(a_id=i,scenario_id=sid,role="private_regression",configurations=profiles,
                              observations="matched",evidence="receipts.json"))
    return {"cases.csv":table(entries),"new_scenarios.csv":table(scenarios)}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--reference",type=Path,help="also compare the old and reference release trees")
    p.add_argument("--private",type=Path,help="also compare evaluator-only receipts and clients")
    args=p.parse_args()
    src=inputs()
    raw=(P/"receipts.json").read_bytes()
    ensure(digest(raw)==SNAPSHOT,"snapshot drift")
    payload=json.loads(raw)
    verify(payload,src,args.reference)
    if args.private:
        ensure(args.reference,"use --reference when checking private files")
        ensure(encode(reduce_rows(args.private,args.reference,src))==raw,"private receipts differ")
    for name,out in tables(payload,src).items():
        ensure((P/name).read_bytes()==out,"table drift "+name)
    print("9 legal regressions, 10 configuration pairs, 20 endpoints x 2 runs. No target replay or approval.")


if __name__=="__main__":
    main()
