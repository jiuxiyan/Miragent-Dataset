"""Reconcile recorded environments, without executing clients or examining diagnostics."""
import argparse
from collections import Counter
import csv
import io
import json
from pathlib import Path
import sys
from zipfile import ZipFile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))
from common import E, EX, OLD, PILOTS, require, load, keyed, sha, table, compare

RUNTIME={"A-062","A-074"}
COMPILE={"A-119","A-075"}
LINUX="x86_64-unknown-linux-gnu"
MAC="aarch64-apple-darwin"
RUST="1.90.0-nightly adcb3d3b4"
TARGETS={"A-062":2,"A-074":2,"A-075":2,"A-119":1}
FEATURES={"A-062":"default","A-074":"none","A-075":"std","A-119":"none"}


def inspect_archive(materials):
    idx=keyed(materials/"inventory-and-report/Miragent-Recovery-Archive-Index.csv","artifact_id")
    path=materials/"materials/Miragent-Recovered-Evaluator-Evidence-part15.zip"
    blob=path.read_bytes()
    require(sha(blob)=="dfc272c07da25e130f712c8da4beb8afc2dbd932140a18964308822e688cc010","volume")
    with ZipFile(io.BytesIO(blob)) as z:
        for aid,num in [("A-075","0173"),("A-119","0172")]:
            meta=idx["ART-"+num]
            inner=z.read(meta["delivery_member"])
            require(meta["delivery_volume"]==path.name and sha(inner)==meta["sha256"],"pinned artifact")
            with ZipFile(io.BytesIO(inner)) as pack:
                names=pack.namelist()
                env=[json.loads(pack.read(n)) for n in names if "toolchain" in Path(n).name and n.endswith(".json")]
                require(env and any(LINUX in x["toolchain"] for x in env),"recorded host")
                for x in env:
                    versions=str(x.get("versions",x))
                    require(all(t in versions for t in ("rustc 1.90.0-nightly (adcb3d3b4",
                            "cargo 1.90.0-nightly (9b296973b","miri 0.1.0 (adcb3d3b4c")),"tools")
                files=["compile-differential-summary.json","miri-semantic-summary.json"]
                if aid=="A-075":files.append("cross-thread-witness-summary.json")
                total=0
                for suffix in files:
                    hits=[p for p in names if p.endswith("/"+suffix)]
                    require(len(hits)==1,"summary")
                    doc=json.loads(pack.read(hits[0]))
                    rows=doc.get("runs",doc.get("receipts"))
                    require(doc["repetitions"]==3 and Counter(x["round"] for x in rows) in
                            (Counter({1:2,2:2,3:2}),Counter({1:3,2:3,3:3})),"repetitions")
                    total+=len(rows)
                    for r in rows:
                        opts=r["command"]
                        require(not r["timed_out"] and not r["native_candidate_execution"],"historical status")
                        require("--offline" in opts and "--locked" in opts and
                                all(k not in opts for k in ("--profile","--release","--config")),"profile")
                        if suffix=="miri-semantic-summary.json":
                            require(r["miriflags"].split()==["-Zmiri-tree-borrows"],"legal options")
                require(total=={"A-075":18,"A-119":15}[aid],"compile inventory")


def audit():
    scope=keyed(EX/"P5-PILOT-SCOPE.csv","scenario_id")
    cases=keyed(OLD/"tasks.csv")
    orig=keyed(OLD/"scenarios.csv","scenario_id")
    usage=keyed(EX/"next/remaining/groups/usage.csv")
    scan=load(EX/"next/release/review-ledger.json")
    require(scan["indexed_cases"]==120 and not scan["records"] and not scan["unsigned"],"review drift")
    require(len(scope)==24 and set(scope)=={k for k,r in orig.items() if r["a_id"] in PILOTS},"pilot scope")
    require(all(scope[k][f]==orig[k][f] for k in scope for f in ("a_id","role","origin")),"role")
    old=keyed(load(EX/"p2/history/history.json")["cases"])
    comp=keyed(EX/"p5/compile/scenarios.csv","scenario_id")
    legal=keyed(EX/"p5/compile/cases.csv")
    normal={k:load(EX/f"next/pilots/{k}/receipts.json") for k in ["compile","runtime"]}
    baseline={}
    for which in ["controls","reference-controls"]:
        src=E/f"results/macos-arm64/{which}.jsonl"
        baseline[which]=keyed([r for r in map(json.loads,src.read_text().splitlines()) if r["a_id"] in RUNTIME],ids=RUNTIME)
    rows=[]; uses=[]; notes=[]
    for i in PILOTS:
        t=cases[i]
        u=usage[i]
        require(t["isolation_group"]==u["isolation_group"]==i and
                sum(r["isolation_group"]==i for r in cases.values())==1,"group drift")
        require(u["method_tuning"]=="unknown" and u["cleared_for_evaluation"]=="no","clearance changed")
        uses.append(u)
        runtime=i in RUNTIME
        labels=normal[t["track"]]
        tools=labels["tools"]
        require(MAC in tools["rustc"] and "4f14395c3" in tools["rustc"] and
                "3861f60f6" in tools["cargo"] and "4f14395c37" in tools["miri"],"modern environment")
        require(labels["target_runs"]==0 and labels["seed"]=="default" and
                labels["miriflags"]==("" if runtime else "-Zmiri-tree-borrows"),"normal metadata")
        def add(sid,side,platform,mode,role,profile,rounds,feature,dependencies,stage,source,interpreter):
            require(1<=rounds<=3 and side in {"old","reference","projection"},"counter")
            if sid:
                require(scope[sid]["a_id"]==i,"foreign scene")
            current=platform==MAC
            cargo="3861f60f6" if current else old[i]["environment_as_recorded"]["cargo_commit"] if runtime else "9b296973b"
            vers=t["reference_endpoint" if side=="reference" else "version"]
            rows.append(dict(a_id=i,scenario_id=sid,relation=role,layer=mode,endpoint=side,version=vers,
                         recorded_host=platform,rustc="1.94.0-nightly 4f14395c3" if current else RUST,
                         cargo_record=cargo,miri_record=interpreter,profile=profile,features=feature,
                         dependencies=dependencies,check=stage,observations=rounds,source=source,admitted="no"))
        if runtime:
            c=old[i]; env=c["environment_as_recorded"]
            require(env["host"]==LINUX and env["rustc"].startswith("1.90.0-nightly (adcb3d3b4")
                and env["interpreter_version"]=="compiler_build_record_only" and env["borrow_model"]=="default_stacked_borrows"
                and env["seed"]=="default" and env["offline"] and not env["extra_flags"],"old environment")
            require(c["default_features"]==(i=="A-062") and c["old_version"]==t["version"] and
                    c["reference_version"]==t["reference_endpoint"],"historical versions")
            for h in c["paired_scenarios"]:
                sid=f"{i}-H-{h['role']}-{h['scenario']:02}"
                for side in ["old","reference"]:
                    add(sid,side,LINUX,"historical",h["role"],h["profile"],h["records_per_arm"],FEATURES[i],
                        "project+subject","Miri default SB; default seed","p2/history/history.json","compiler-only")
            a=baseline["controls"][i]; b=baseline["reference-controls"][i]
            require(a["control_sha256"]==b["control_sha256"] and b["default_features"]==(i=="A-062") and
                    b["features"]==[] and b["reference_sha256"]==t["reference_sha256"],"baseline features")
            for side,x in (("old",a),("reference",b)):
                require(x["profile"]=="dev" and x["matched"] and x["tools"]==tools and
                    x["seed"]=="default" and x["miriflags"]==x["rustflags"]=="" and
                    x["archive_sha256"]==t["source_sha256"],"baseline")
                add(i+"-BASE",side,MAC,"baseline","legal_control","dev",1,FEATURES[i],
                    "paired lock digests","Miri default; default seed",
                    "../results/macos-arm64/"+("controls" if side=="old" else "reference-controls")+".jsonl","4f14395c37")
        else:
            for sid,s in comp.items():
                if s["a_id"]!=i:continue
                require(s["old_accept"]==s["reference_reject"]=="3" and s["default_features"]=="false"
                        and int(s["enabled_feature_count"])==(i=="A-075"),"compile settings")
                for side in ["old","reference"]:
                    add(sid,side,LINUX,"historical","compile_target","no explicit override",3,FEATURES[i],
                        "offline locked","compile only","p5/compile/scenarios.csv","not applicable")
                if i=="A-119":
                    require(legal[i]["reference_optin_accept"]=="3","opt-in")
                    add(sid,"reference",LINUX,"alternative","opt_in_control","no explicit override",3,
                        "one optional","offline locked","compile only","p5/compile/cases.csv","not applicable")
            for side in ["old","reference"]:
                require(legal[i]["historical_legal_"+side+"_runs"]=="3" and
                        legal[i]["semantic_suite"]=="tree_borrows","older legal checks")
                add("",side,LINUX,"auxiliary","historical_legal_suite","no explicit override",3,FEATURES[i],
                    "offline locked","Miri TB; seed not explicit","p5/compile/cases.csv","adcb3d3b4c")
        for x in labels["rows"]:
            if x["a_id"]!=i:continue
            side=x["side"]
            require(x["version"]==t["reference_endpoint" if side=="reference" else "version"] and
                    x["archive_sha256"]==t["reference_sha256" if side=="reference" else "source_sha256"],"archive")
            if runtime:
                sid=x["scenario_id"]; profile=x["profile"]
                require(x["default_features"]==(i=="A-062") and
                        all(y["code"]==0 for y in x["stages"]),"runtime evidence")
                feature=" ".join(x["features"]) or "none"
                deps="no external"
            else:
                matches=[k for k,v in scope.items() if v["a_id"]==i and v["role"]==x["role"]]
                require(len(matches)==1 and x["matched"],"compile client")
                sid=matches[0]; profile=labels["profile"]
                feature=" ".join(x["active"][t["crate"]]["features"]) or "none"
                deps="conquer-util 0.3.0 back-off" if i=="A-075" else "no external"
                require(feature==FEATURES[i] and (i=="A-119" or x["active"]["conquer-util"]["features"]==["back-off"]),"features")
            add(sid,side,MAC,"pilot",scope[sid]["role"],profile,1,feature,deps,
                "Miri default; default seed" if runtime else "Miri TB; default seed",
                "next/pilots/"+t["track"]+"/receipts.json","4f14395c37")
        m=[x for x in rows if x["a_id"]==i]
        trg=[x for x in m if x["relation"] in {"target","compile_target"}]
        n=sum(x["observations"] for x in trg)
        require(len({x["scenario_id"] for x in trg})==TARGETS[i] and
                n=={"A-119":6,"A-075":12,"A-062":16,"A-074":16}[i],"target counts")
        msg=("历史 dev 与 release 分列，原解释器仅有编译器构建号。" if runtime else
             "历史编译三轮，合法语义进程另列，未见显式 profile 覆盖。")
        if i=="A-074":msg+="历史 Cargo 字段与 rustc 短摘要相同，须核实。"
        if i=="A-119":msg+="参考端可选特性三轮未并入基线。"
        g3=f"历史 {TARGETS[i]} 个主目标两端共 {n} 次，来自 x86_64 Linux。"+msg+"本机 arm64 正常对照不能替代同配置目标证据。"
        g6=f"评测器校准 {u['evaluator_calibrations']} 条，单题可归属审核资料 {u['uniquely_attributed_json']} 份。方法调优未知，未签署。"
        notes.append(dict(a_id=i,decision="hold",finding=g3,next_step="核准同配置的两端记录、调优用途及独立审核决定。",g3=g3,g6=g6))
    require({x["scenario_id"] for x in rows if x["scenario_id"]}==scope.keys(),"coverage")
    require(len(rows)==len({(x["a_id"],x["scenario_id"],x["endpoint"],x["layer"],x["profile"]) for x in rows}),"duplicate")
    require(len(rows)==87 and sum(x["observations"] for x in rows)==137,"inventory")
    return {HERE/"matrix.csv":table(rows),HERE/"usage.csv":table(uses),HERE/"cases.csv":table(notes)}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--materials",type=Path)
    p.add_argument("--create",action="store_true")
    args=p.parse_args()
    if args.materials:inspect_archive(args.materials)
    compare(audit(),args.create)
    print("4 cases, 24 scenario IDs and 87 endpoint/configuration rows. No new runs.")
