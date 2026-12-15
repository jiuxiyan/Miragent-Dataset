"""P5.9. Verify archived identities and observations without executing any program from an archive."""
import argparse
from collections import Counter
import csv
from hashlib import sha256
import io
import json
from pathlib import Path, PurePosixPath
import re
import tarfile
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
EX = HERE.parents[2]
E = EX.parent
ROOT = E.parent
P5 = EX / "next"
B = P5 / "v1-candidate.2"
C = ("A-007", "A-019", "A-029", "A-076")
SIX = C + ("A-036","A-089")
INDEX = {
    "A-007":"87ce06d76714cbeb45189ab8ffd680a52d8dd1a1b948f3cb5884846885921f0e",
    "A-019":"92b77dc719b1db8029081d3a2d977b9dec8a92691d25eb0919b3f59c35024ae2",
    "A-029":"425015eb390831e3af49694dd733c341b8558f6096898350e7e17419c9afe7bd",
    "A-076":"beb088b691aaa428ab0411f268f0f7651d484f374afb93171ab68eefee6b3928",
}
VOL = {"0377":"dfc272c07da25e130f712c8da4beb8afc2dbd932140a18964308822e688cc010",
       "0110":"2c25f137866bd9fecf608c631f3a2c486bebf6cfbc9dd84e2cebf2704e5b70f1"}
ARCHIVE_HASH = "24f083d11b8824dbfae876872dc5229a775381befa9f8d69ebf7eefd1f9e1f6a"
PINS = ["data/endpoints.csv","data/projects.jsonl","results/macos-arm64/reference-controls.jsonl",
        "execution/p3/bindings/runtime.csv","execution/p3/bindings/historical.csv",
        "execution/p4/projects/views.csv","execution/p4/controls/held.json",
        "execution/next/remaining/recovery/observation.json","execution/next/priority/compat/receipts.json",
        "execution/next/priority/normal/receipts.json","execution/next/priority/normal/cases.csv",
        "execution/next/remaining/visibility.csv","execution/next/v1-candidate.2/scenarios.csv",
        "execution/next/v1-candidate.2/tasks.csv"]


def require(ok, msg="archived observation mismatch"):
    if not ok:
        raise ValueError(msg)


def sha(b):
    return sha256(b).hexdigest()


def pinned(path, expected):
    require(path.is_file() and not path.is_symlink(), "missing material")
    b=path.read_bytes()
    require(sha(b)==expected, "input changed")
    return b


def rows(path):
    with path.open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f,strict=True))


def unique(seq,key="a_id"):
    out={r[key]:r for r in seq}
    require(len(out)==len(seq), "duplicate identifier")
    return out


def csv_out(seq):
    w=io.StringIO(newline="")
    d=csv.DictWriter(w,list(seq[0]),lineterminator="\n")
    d.writeheader()
    d.writerows(seq)
    return w.getvalue().encode("utf-8-sig")


def bundle(path,first,second):
    reg=path/"inventory-and-report/Miragent-Recovery-Archive-Index.csv"
    pinned(reg,ARCHIVE_HASH)
    idx=unique(rows(reg),"artifact_id")
    v=idx["ART-"+first]["delivery_volume"]
    with ZipFile(io.BytesIO(pinned(path/"materials"/v,VOL[first]))) as outer:
        zips=[]
        for k in [first,second]:
            r=idx["ART-"+k]
            require(v==r["delivery_volume"])
            b=outer.read(r["delivery_member"])
            require(sha(b)==r["sha256"])
            z=ZipFile(io.BytesIO(b))
            require(len(z.namelist())==len(set(z.namelist())))
            zips.append(z)
        return zips


def load_index(private,i,ep):
    doc=json.loads(pinned(private/"cases"/i/"index.json",INDEX[i]))
    require(all(doc[k]==ep[k] for k in ("case_id","source_sha256","reference_sha256")))
    return doc


def obj(raw, row):
    h=row["sha256"]
    require(re.fullmatch(r"[a-f0-9]{64}",h))
    return pinned(raw/"objects"/h[:2]/h,h)


def history(i,n,old,reject,missing=0):
    return dict(a_id=i,scenario_id=f"{i}-H59-{n:02}",origin="archived_only",
                profiles="debug release" if i in C[:2] else "SB TB",
                old_target_observations=old,old_missing_process_metadata=missing,
                reference_normal=int(i=="A-007")*2,reference_compile_reject=reject,
                reference_runtime_executions=int(i=="A-007")*2,decision="hold",scoring="no")


def legacy(i,ep,doc,raw,z,harness):
    projects=[r for r in map(json.loads,(E/"data/projects.jsonl").read_text().splitlines()) if r["a_id"]==i]
    by_project=unique(projects,"project")
    baseline=next(r for r in map(json.loads,(E/"results/macos-arm64/reference-controls.jsonl").read_text().splitlines())
                  if r["a_id"]==i)
    require(len(by_project)==2 and baseline["project"] in by_project)
    old=unique(rows(EX/"p3/bindings/runtime.csv"))[i]
    require(old["index_sha256"]==INDEX[i] and all(old[k]=="2" for k in
          ("original_project_pairs","pairs_with_both_original_locks","identical_source_sets")))
    logs=[x for x in doc["members"] if "raw_run_log" in x["roles"] and x["artifact_id"]=="ART-0377"]
    require(len(logs)==8)
    seen=set()
    for pr in projects:
        prefix=pr["original_package"]
        require(prefix.endswith("-old"))
        old_path="harness/"+prefix
        new_path=old_path[:-3]+"new"
        require(sha(harness.read(old_path+"/Cargo.toml"))==pr["original_manifest_sha256"])
        require(sha(harness.read(old_path+"/Cargo.lock"))==pr["lock_sha256"])
        label="control" if pr["project"]==baseline["project"] else "target"
        for f in pr["src_files"]:
            require(harness.read(old_path+"/"+f)==harness.read(new_path+"/"+f))
        for side,root,ver in [("old",old_path,ep["version"]),("new",new_path,ep["reference_endpoint"])]:
            lock=harness.read(root+"/Cargo.lock").decode()
            require(('name = "'+ep["crate"]+'"\nversion = "'+ver+'"') in lock)
            stem=PurePosixPath(root).name.split("-",1)[1]+"-"
            for prof in ["debug","release"]:
                entries=[q for q in logs if PurePosixPath(q["member"]).name.startswith(stem)
                         and q["member"].endswith(prof+".log")]
                require(len(entries)==1)
                row=entries[0]
                require(row["fixed_arm"]==(side=="new"))
                name=row["member"]
                require(name not in seen and obj(raw,row)==z.read(name))
                seen.add(name)
                code=int(z.read(name[:-3]+"rc").decode().strip().removeprefix("rc="))
                is_old_target=label=="target" and side=="old"
                rejection=label=="target" and side=="new" and i=="A-019"
                require(("miri_ub_report" in row["roles"])==is_old_target)
                require((code!=0)==(is_old_target or rejection))
    require(len(seen)==8)
    previous=[r for r in rows(EX/"p3/bindings/historical.csv") if r["a_id"]==i]
    for prof in ["debug","release"]:
        rc=Counter()
        for r in previous:
            if r["configuration"]==prof:rc[r["side"],r["result"]]+=int(r["records"])
        ref="compile_reject" if i=="A-019" else "rc0"
        require(rc==Counter([("old","ub"),("old","rc0"),("ref",ref),("ref","rc0")]))
    return [history(i,1,2,2 if i=="A-019" else 0)]


def chosen_receipts(i,raw,doc,z,key):
    members=[m for m in doc["members"] if m["artifact_id"]=="ART-"+key]
    audit=[]
    for m in members:
        if "audit_or_receipt" in m["roles"] and m["member"].endswith(".json"):
            b=obj(raw,m)
            require(b==z.read(m["member"]))
            v=json.loads(b)
            if v.get("case_id")==doc["case_id"] and "compile_outcomes" in v:
                audit.append(v)
    require(len(audit)==1 and audit[0]["all_checks_passed"] is True)
    ar={sha(z.read(n)) for n in z.namelist() if n.endswith(".crate")}
    require({doc["source_sha256"],doc["reference_sha256"]}<=ar)
    return audit[0],{x["sha256"] for x in members if "harness_entry" in x["roles"]}


def suffix(z, name, digest):
    parts=PurePosixPath(name).parts
    found=[]
    for path in z.namelist():
        p=PurePosixPath(path).parts
        depth=min(len(parts),len(p))
        if depth>=2 and parts[-depth:]==p[-depth:] and sha(z.read(path))==digest:
            found.append(path)
    require(len(found)==1,"missing or ambiguous archive member")


def check_pipes(z,run):
    for stream in ("stdout","stderr"):
        suffix(z,run[stream+"_file"],run[stream+"_sha256"])


def archive029(i,doc,raw,z):
    info,entries=chosen_receipts(i,raw,doc,z,"0113")
    require(info["root_count"]==1 and len(info["compile_outcomes"])==6)
    records=unique(info["complete_process_receipts_rechecked"],"path")
    require(len(records)==31)
    for name,r in records.items():
        suffix(z,name,r["sha256"])

    def receipt(r):
        hits=[p for p in z.namelist() if p.endswith(r["receipt"])]
        require(len(hits)==1)
        rec=[s for n,s in records.items() if hits[0].endswith(n)]
        require(len(rec)==1)
        b=z.read(hits[0])
        require(rec[0]["sha256"]==sha(b))
        v=json.loads(b)
        require(v["exit_code"]==rec[0]["exit_code"] and v["timeout"] is False)
        check_pipes(z,v)
        return v

    arms={}
    for r in info["compile_outcomes"]:
        v=receipt(r)
        endpoint=r["endpoint"]
        require(v["endpoint"]==endpoint and v["source_sha256"] in entries)
        suffix(z,v["source_file"],v["source_sha256"])
        require(v["exit_code"]==(0 if endpoint=="old" else 101))
        require(v["error_codes"]==([] if endpoint=="old" else ["E0451"]))
        arms.setdefault(v["source_sha256"],[]).append(endpoint)
    require(len(arms)==2 and all(sorted(v)==["new","old","rootfix"] for v in arms.values()))
    runs=[]
    for r in info["old_UB_models"]:
        v=receipt(r)
        require(v["reached_runtime"] is True and v["miri_undefined_behavior_marker"] is True)
        require(v["exit_code"]==1 and r["stderr_sha256"]==v["stderr_sha256"])
        suffix(z,v["source_file"],v["source_sha256"])
        runs.append((r["model"],v["source_sha256"]))
    require(sorted(m for m,_ in runs)==["stacked","tree"] and len({h for _,h in runs})==1)
    require(runs[0][1] in arms)
    # Only that one source has archived runtime observations for this scenario.
    require(info["ordinary_message_passes"]==info["generated_constant_passes"]==9)
    require(len(info["legal_control_passes"])==18)
    legal=set()
    for r in info["legal_control_passes"]:
        v=receipt(r)
        require(v["pass"] is True and v["exit_code"]==0 and v["endpoint"]==r["endpoint"])
        legal.add((r["kind"],r["engine"],r["endpoint"]))
    require(len(legal)==18)
    return [history(i,1,2,1)]


def archive076(i,doc,raw,z):
    info,entries=chosen_receipts(i,raw,doc,z,"0110")
    require(info["counts"]["root_count"]==1 and len(entries)==3)
    comp=unique(info["compile_outcomes"],"id")
    runtime=unique(info["runtime_outcomes"],"id")
    require(len(comp)==12 and len(runtime)==15)
    jobs=[]
    for n in z.namelist():
        if n.endswith(".json"):
            for r in json.loads(z.read(n)).get("jobs",[]):
                if r["id"] in comp or r["id"] in runtime:jobs.append(r)
    require(set(unique(jobs,"id"))==set(comp)|set(runtime))
    hashes=set(info["source_sha256"].values())
    require(entries<hashes and len(hashes)==4)
    arms={h:[] for h in hashes}
    models={h:[] for h in entries}
    lost=Counter()
    for r in jobs:
        h=r["source_sha256"]
        require(h in hashes)
        check_pipes(z,r)
        if r["id"] in comp:
            rejection=h in entries and r["endpoint"]!="old"
            require(r["runtime_executed"] is False and r["timeout"] is False)
            require(r["exit_code"]==(101 if rejection else 0))
            require(bool(r["specific_trait_diagnostic"])==rejection)
            require(comp[r["id"]]["independent_verdict"]==(
                    "specific_E0277_rejection_not_runtime_pass" if rejection else "compile_accepted"))
            arms[h].append(r["endpoint"])
        else:
            v=runtime[r["id"]]
            require(all(v[k]==r[k] for k in ("engine","endpoint","target","exit_code","stderr_sha256")))
            if h in entries:
                require(r["endpoint"]=="old" and r["reached_runtime"] is True and
                        r["miri_undefined_behavior"] is True)
                models[h].append(r["engine"])
                if r.get("reused_existing_logs"):
                    require(r["exit_code"] is None and r["timeout"] is None)
                    lost[h]+=1
                else:require(r["exit_code"]==1 and r["timeout"] is False)
            else:
                require(r["exit_code"]==0 and r["timeout"] is False and v["independent_verdict"]=="legal_semantics_pass")
    require(all(sorted(v)==["new","old","rootfix"] for v in arms.values()))
    require(all(sorted(v)==["miri-default-stacked-borrows","miri-tree-borrows"] for v in models.values()))
    require(sum(lost.values())==1)
    return [history(i,n,2,1,lost[h]) for n,h in enumerate(sorted(entries),1)]


def all_archive(materials,private,ep):
    logs,original=bundle(materials,"0377","0381")
    entries=[]
    for i in C[:2]:
        entries+=legacy(i,ep[i],load_index(private,i,ep[i]),private,logs,original)
    queue,packet=bundle(materials,"0110","0113")
    for i,z,func in [(C[2],packet,archive029),(C[3],queue,archive076)]:
        entries+=func(i,load_index(private,i,ep[i]),private,z)
    return entries


def scene_rows(entries):
    old=rows(B/"scenarios.csv")
    require(not any(r["a_id"] in C and r["role"]=="target" for r in old), "duplicate previous scenario")
    prior=unique(old,"scenario_id")
    require(len(unique(entries,"scenario_id"))==6 and Counter(r["a_id"] for r in entries)==
            Counter({"A-007":1,"A-019":1,"A-029":1,"A-076":3}), "scenario registry scope")
    result=[]
    for r in entries:
        i=r["a_id"];sid=r["scenario_id"]
        require(sid.startswith(i+"-H59-") and sid not in prior and r["scoring"]=="no" and r["decision"]=="hold")
        require(r["origin"]=="archived_only" and int(r["old_target_observations"])==2)
        kind="normal" if i=="A-007" else "compile_rejection"
        require(int(r["reference_runtime_executions"])==int(r["reference_normal"])==2*(i=="A-007"))
        require(int(r["reference_compile_reject"])=={"A-007":0,"A-019":2,"A-029":1,"A-076":1}[i])
        obs="archived old_runtime_flag / reference_"+kind
        if int(r["old_missing_process_metadata"]):
            require(i=="A-076")
            obs+="; one old process record incomplete"
        result.append(dict(a_id=i,scenario_id=sid,role="target",configurations=r["profiles"],
                           observations=obs,evidence="history.csv"))
    require(sum(int(r["old_missing_process_metadata"]) for r in entries)==1)
    return result


def private_contract(private,ep):
    # This is a precondition audit of an existing normal client. Do not run it or publish its contents.
    reports=unique([r for r in load(P5/"priority/compat/receipts.json")["rows"]
                    if r["a_id"]=="A-036"],"side")
    require(set(reports)=={"old","reference"})
    f=private/"p53-compat/A-036.rs"
    client=pinned(f,reports["old"]["test_sha256"]).decode("utf-8")
    require(sha(client.encode())==reports["reference"]["test_sha256"])
    require(reports["old"]["adapt"] is False and reports["reference"]["adapt"] is True)
    literal=re.search(r"const (\w+): *\[\w+; *(\d+)\] *= *\[([\d, ]+)\]",client)
    require(literal)
    values=list(map(int,literal.group(3).strip(", ").split(",")))
    require(len(values)==len(set(values))==int(literal[2]))
    constructors=[list(map(int,re.findall(r"\b(\d+)\w*",x))) for x in re.findall(r"::new\(([^)]+)\)",client)]
    require([len(x) for x in constructors]==[2,1])
    require(constructors[0][0] not in values and constructors[0][-1]==constructors[1][-1]>=len(values))
    require(client.count(literal[1]+".iter().enumerate()")==2 and
            re.search(r"derive\([^)]*\bOrd\b[^)]*\)",client))
    def integer(pattern):
        match=re.search(pattern,client)
        require(match)
        return int(match[1])
    end=integer(r"fn expiration.*?\{ *(\d+)")
    begin=integer(r"\.insert\(\w+\(\w+\), *\w+, *(\d+)")
    read=integer(r"\.get_value\((\d+)")
    require(begin<=read<end)
    requirements=[
        ("version","source_sha256",ROOT/"Miragent-A120/cases/A-036/source","src/tree.rs",
         ("pub struct Tree<T>", "pub fn insert(&mut self, value: T)", "pub fn find(&self, value: T) -> Option<T>")),
        ("reference_endpoint","reference_sha256",ROOT/"reference","src/key/exp.rs",
         ("pub trait KeyExpCollection<K, E, V>", "fn insert(&mut self, key: K, val: V, time: E)",
          "fn get_value(&mut self, time: E, key: K) -> Option<V>"))]
    for ver,key,folder,filename,markers in requirements:
        package=ep["crate"]+"-"+ep[ver]
        with tarfile.open(fileobj=io.BytesIO(pinned(folder/(package+".crate"),ep[key])),mode="r:gz") as tar:
            source=tar.extractfile(package+"/"+filename).read().decode()
            require(all(marker in source for marker in markers))
    return dict(client_identity=True,common_data_order=True,keys_distinct=True,capacity_checked=True,
                placeholder_separate=True,order_derived=True,validity_preconditions_checked=True,
                same_interface=False,semantic_equivalence="unconfirmed",cause="undetermined",rerun=False)


def disagreement():
    d=load(P5/"priority/compat/receipts.json")
    by_side=unique([r for r in d["rows"] if r["a_id"]=="A-036"],"side")
    older=unique([r for r in rows(B/"scenarios.csv") if r["a_id"]=="A-036"],"scenario_id")
    require(older["A-036-P3"]["observations"]=="matched"
            and older["A-036-P53-C"]["observations"]=="old_matched_reference_assertion_mismatch")
    for k,v in by_side.items():
        require([p["exit_code"] for p in v["phases"]]==[0,0,0 if k=="old" else 101])
        require(v["matched"] is (k=="old"))
    require(len(by_side)==2 and {v["side"] for v in by_side.values()}=={"old","reference"})
    # A-089 uses public stage summaries only. No additional source, input or log search.
    s=load(P5/"remaining/recovery/observation.json")
    h=load(EX/"p4/controls/held.json")
    require(s["a_id"]==h["a_id"]=="A-089" and s["confirmed_cause"] is None and
            s["mappings_to_archived_clients_verified"]==0 and not s["new_run"])
    observed=unique(h["individual_runs"],"side")
    for k,rc in [("old",[0,0,1]),("reference",[0,0,0])]:
        record=observed[k]
        require([p["stage"] for p in record["phases"]]==s["stage_order"]==["metadata","check","miri"])
        require([p["exit_code"] for p in record["phases"]]==s[k+"_stage_exits"]==rc)
        require(record["matched"] is (k=="reference"))
    require(len(observed)==2 and s["metadata_matched_views"]==3)


def load(p):
    return json.loads(p.read_bytes())


def normal(i,ep):
    reg=[r for r in load(P5/"priority/normal/receipts.json")["rows"] if r["a_id"]==i]
    require(len(reg)==2 and {r["side"] for r in reg}=={"old","reference"})
    require(len({r["control_sha256"] for r in reg})==1)
    for r in reg:
        field="source_sha256" if r["side"]=="old" else "reference_sha256"
        require(r["matched"] is True and r["archive_sha256"]==ep[field] and
                r["case_id"]==ep["case_id"] and len(r["runs"])==2)
    require({r["role"] for r in rows(B/"scenarios.csv") if r["a_id"]==i and r["observations"]=="matched"}==
            {"legal_control","private_regression"})
    if i in C[2:]:
        views=[r for r in rows(EX/"p4/projects/views.csv") if r["a_id"]==i]
        require(len(views)==2 and {r["binding"] for r in views}=={"old","reference"})
        require(all(r["metadata"]=="metadata_matched" and r["manifest_evidence"]=="suffix_equal" for r in views))


def cases(hist):
    visible=unique(rows(P5/"remaining/visibility.csv"))
    existing=unique(rows(P5/"priority/normal/cases.csv"))
    contract={
        "A-007":("原卷核到一项历史主场景。旧端与参考端各两种配置，参考端均正常退出。",
                 "确认主场景的预期输出与合法解码后置状态，另补同环境记录及审核。"),
        "A-019":("两种历史配置均有同一主场景。参考端均在编译阶段拒绝，合法对照两端通过。",
                 "确认拒绝的诊断归属和合法客户端应保留的接口，补同环境记录及审核。"),
        "A-029":("两组编译材料中仅一组同时有双模型旧端运行记录。另一组单列为编译旁证。",
                 "核实另一组的任务边界、受支持的合法接口、生成源归属与原目录实际依赖。"),
        "A-076":("同一历史候选下可区分 3 个场景。6 条旧端模型记录中 1 条复用旧日志，退出值与超时字段缺失。",
                 "单独补缺失的进程证据，审查三场景的共同任务边界和并发语义覆盖。"),
        "A-036":("容量、键值区分与时间前提的静态检查未发现明显冲突。两版接口语义不同，既有正常对照结论只适用于原范围。",
                 "先由独立人员确认接口适配、时效语义和观察范围，保留新旧结果，暂不将争议对照用于计分。"),
        "A-089":("两端均完成解析和类型检查，解释执行阶段状态不同。原有脱敏记录无法唯一关联历史客户端或判定原因。",
                 "须有可归属同一正常客户端和同一配置的原始行为记录，才能核清判断依据。")}
    records=[]
    for i in SIX:
        finding,action=contract[i]
        parts=[r for r in hist if r["a_id"]==i]
        g1=f"归属 {len(parts)} 个历史逻辑场景，未核准计分边界。" if parts else "分歧只作正常观察，未新增主目标。"
        g2=visible[i]["next_step"]
        g3="历史证据可定位，未复验目标，正常回执不代替同配置目标记录。" if parts else finding
        if i in C:
            g4=existing[i]["g4"]
            g5="正常客户端已核两端摘要，未证明实际候选修复工作树绑定。"
        elif i=="A-036":
            g4="原单元素行为成立，新增多元素观察不一致。查询是否改变状态与接口契约仍须复核。"
            g5="同一客户端按端点选择不同接口，尚无获准候选变更。"
        else:
            g4="只有阶段状态，无法核准完整行为契约或独立性。"
            g5="三份历史工程视图均无法与本次脱敏状态唯一关联。"
        records.append(dict(a_id=i,decision="hold",finding=finding,next_step=action,g1=g1,g2=g2,g3=g3,
                   g4=g4,g5=g5,g6="未有正式签署，用途待核。",new_target_scenarios=len(parts),
                   new_executions=0,ready_for_submission="no"))
    return records


def json_out(obj):
    return (json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode()


def historical_format(h):
    check=unique(rows(EX/"p3/bindings/runtime.csv"))
    for i in C[:2]:
        require(check[i]["index_sha256"]==INDEX[i] and check[i]["historical_rows_checked"]=="8")
    expected=[history("A-007",1,2,0), history("A-019",1,2,2), history("A-029",1,2,1)]
    expected.extend(history("A-076",n,2,1,int(n==1)) for n in range(1,4))
    require(csv_out(expected)==csv_out(h),"historical table differs")


def build(full=False,private=None,materials=None):
    hashes={name:sha((E/name).read_bytes()) for name in PINS}
    require(hashes==load(HERE/"inputs.json"), "upstream files changed")
    endpoints=unique(rows(E/"data/endpoints.csv"))
    task=unique(rows(B/"tasks.csv"))
    for i in SIX:
        require(task[i]["track"]=="runtime" and task[i]["decision"]=="hold" and
                all(endpoints[i][field]==task[i][field] for field in
                    ["case_id","version","reference_endpoint","source_sha256","reference_sha256"]))
    for i in C:normal(i,endpoints[i])
    disagreement()
    if full:
        entries=all_archive(materials,private,endpoints)
        review=private_contract(private,endpoints["A-036"])
    else:
        entries=rows(HERE/"history.csv")
        review=load(HERE/"contract.json")
    historical_format(entries)
    require(review==dict(client_identity=True,common_data_order=True,keys_distinct=True,capacity_checked=True,
                placeholder_separate=True,order_derived=True,validity_preconditions_checked=True,
                same_interface=False,semantic_equivalence="unconfirmed",cause="undetermined",rerun=False))
    return {"cases.csv":csv_out(cases(entries)),"history.csv":csv_out(entries),
            "contract.json":json_out(review),"new_scenarios.csv":csv_out(scene_rows(entries))}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full",action="store_true")
    parser.add_argument("--private",type=Path,default=ROOT.parent/"Miragent-A120-private")
    parser.add_argument("--materials",type=Path,default=ROOT/"Miragent-Recovered-All-Materials")
    parser.add_argument("--write",action="store_true")
    args=parser.parse_args()
    require(not args.write or args.full, "only a full recount may write derived tables")
    results=build(args.full,args.private,args.materials)
    for name,b in results.items():
        f=HERE/name
        if args.write:f.write_bytes(b)
        require(f.read_bytes()==b,name+" mismatch")
    print("Full archive recount." if args.full else "Public evidence consistency only.")
    print("6 cases held, 6 historical target records over 4 IDs, no new executions.")


if __name__=="__main__":
    main()
