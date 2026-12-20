"""Reconcile selected historical observations for P5.17 and P5.18. No project execution."""
import argparse
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path, PurePosixPath

HERE = Path(__file__).resolve().parent
_spec = spec_from_file_location("q2_audit", HERE.parent / "q2/audit.py")
q = module_from_spec(_spec)
_spec.loader.exec_module(q)
from recover import project_views

require, single, digest = q.require, q.single, q.digest


def views(ep, doc, raw):
    records = [(m["artifact_id"],m["member"],m["sha256"],m["roles"],m["binding"],m["fixed_arm"])
               for m in doc["members"]]
    result = project_views(ep, records, raw)
    require(result == doc["projects"],"reconstructed views differ")
    key = single({p["instances"][0]["artifact_id"] for p in result})
    archive = q.archive(key)
    role = defaultdict(set)
    for k, name, h, roles, _, _ in records:
        for r in roles:
            role[r].add(h)
        if k == key and any(r in roles for r in ("harness_entry","functional_test","environment")):
            require(digest(archive.read(name))==h)
    profiles = Counter(p["binding"] for p in result)
    linked = Counter(p["binding"] for p in result if p["lock_state"]=="linked")
    require(set(linked)==set(profiles)=={"old","reference"})
    counters = dict(old_views=profiles["old"],reference_views=profiles["reference"],
                    linked_old=linked["old"],linked_reference=linked["reference"],
                    occurrences=sum(len(p["instances"]) for p in result),
                    controls_without_entry_overlap=len(role["functional_test"]-role["harness_entry"]),
                    controls_with_entry_overlap=len(role["functional_test"]&role["harness_entry"]))
    return key, archive, counters


def matrix(ep, doc, key, z):
    source=single(n for n in z.namelist() if n.endswith("-formal-miri-matrix.json"))
    m=json.loads(z.read(source))
    require({ep["source_sha256"],ep["reference_sha256"]} <=
            {digest(z.read(n)) for n in z.namelist() if n.endswith(".crate")})
    if "case_id" in m:
        require(m["case_id"]==ep["case_id"])
    require(m["borrow_model"].startswith("default-stacked-borrows"))
    require(not m.get("weakening_flags_used") and not m.get("native_candidate_executions"))
    old,new=ep["version"],ep["reference_endpoint"]
    if "jobs" in m:
        require(m["all_expectations_met"] and m["total_jobs"]==len(m["jobs"]))
        require((m["crate"],m["vulnerable_version"],m["fixed_version"])==(ep["crate"],old,new))
    logs={r["sha256"] for r in doc["members"] if r["artifact_id"]==key and "raw_run_log" in r["roles"]}
    obs={}
    paths=set()
    hashes=set()
    rows=m.get("jobs",m.get("results"))
    for r in rows:
        path=q.logged(z,r)
        h=digest(z.read(path))
        require(path not in paths and h in logs)
        hashes.add(h)
        paths.add(path)
        if "jobs" in m:
            require(r["expectation_met"] and r["observed_ub"]==r["expected_ub"] and r["observed_rc"]==r["expected_rc"])
            label=r["bin"],r["rep"],r["version"]
            status="flag" if r["observed_ub"] else "defined_abort" if r.get("observed_defined_abort") else "normal"
            require(r["observed_rc"]==int(status!="normal"))
        else:
            require(not r["native_candidate_execution"] and r["borrow_model"]==m["borrow_model"])
            label=r["binary"],r["repetition"],r["version"]
            status={"miri_ub":"flag","miri_clean_rc0":"normal"}[r["classification"]]
            require(r["exit_code"]==int(status=="flag"))
        require(label not in obs and r["version"] in (old,new))
        obs[label]=status
    targets={b for (b,t,v),s in obs.items() if v==old and s=="flag"}
    require(len(targets)==(2 if ep["a_id"]=="A-091" else 1))
    rejection=ep["a_id"]=="A-057"
    if rejection:
        rec=m["compile_rejection_0_3_0"]
        require(rec["rejected_as_expected"] and rec["exit_code"]==101 and not rec["native_candidate_execution"])
        path=q.logged(z,rec)
        require(path not in paths)
        paths.add(path)
        hashes.add(digest(z.read(path)))
    details=[]
    for b in targets:
        a={t:s for (name,t,v),s in obs.items() if name==b and v==old}
        f={t:s for (name,t,v),s in obs.items() if name==b and v==new}
        require(set(a.values())=={"flag"} and len(a) in (3,5))
        if rejection:
            require(not f)
            details.append((b,"SB",len(a),"reject",1))
        else:
            require(set(a)==set(f))
            expected="defined_abort" if ep["a_id"]=="A-093" else "normal"
            require(set(f.values())=={expected})
            details.append((b,"SB",len(a),expected,len(f)))
    controls=[s for (b,_,_),s in obs.items() if b not in targets]
    require(controls and set(controls)=={"normal"})
    return details,len(paths),len(hashes),len(controls),digest(z.read(source))


def selected(ep, doc, key, z):
    i, old, new = ep["a_id"],ep["version"],ep["reference_endpoint"]
    names=[n for n in z.namelist() if ep["case_id"] in PurePosixPath(n).parts]
    def member(suffix):
        return single(n for n in names if n.endswith(suffix))
    source=member("/validation-final-B015.json" if i=="A-107" else "/selected-final-validation.json")
    m=json.loads(z.read(source))
    if i not in ("A-056","A-077"):
        require(m["case_id"]==ep["case_id"])
    logs={r["sha256"] for r in doc["members"] if r["artifact_id"]==key and "raw_run_log" in r["roles"]}
    paths=set()
    hashes=set()
    flags={r["sha256"] for r in doc["members"] if r["artifact_id"]==key and "miri_ub_report" in r["roles"]}
    def check_log(name, expected=None, old_flag=None):
        n=member("/"+PurePosixPath(name).name)
        h=digest(z.read(n))
        require(n not in paths and h in logs and (expected is None or h==expected),"unbound selected log")
        if old_flag is not None:
            require((h in flags)==old_flag,"historical role mismatch")
        hashes.add(h)
        paths.add(n)
    if i=="A-107":
        pairs=defaultdict(set)
        controls=0
        for arm in ("sb","tb"):
            index=m["selected_matrices"][arm]
            data=json.loads(z.read(member("/"+index["file"])))
            rows=data if isinstance(data,list) else data["runs"]
            require(index["all_expected_matched"] and index["runs"]==len(rows)==54)
            cells={}
            for r in rows:
                check_log(r["log"],r["sha256"])
                k=r["version"],r["binary"],r["repeat"]
                require(r["mode"]==arm and r["matched"] and r["outcome"]==r["expected"] and k not in cells)
                cells[k]=r
            for (version,b,t),r in cells.items():
                if version!=old:
                    continue
                peer=cells[new,b,t]
                require(peer["outcome"]=="pass" and peer["exit"]==0)
                if r["outcome"].endswith("_ub"):
                    require(r["exit"]==1)
                    pairs[b].add((arm,t))
                elif r["outcome"]=="pass":
                    controls+=2
                else:
                    require(r["outcome"]=="drop_count_assertion" and r["exit"]==101)
        require(len(pairs)==3 and all(len(s)==6 for s in pairs.values()))
        return [(b,"SB TB",6,"normal",6) for b in pairs],len(paths),len(hashes),controls,digest(z.read(source))
    formats={"A-056":"b011-final-miri-commands.json","A-077":"b010-final-validation-commands.json",
             "A-014":"b009-genericarray-matrix.json","A-064":"b013-miri-matrix.json"}
    if i in formats:
        extra=json.loads(z.read(member("/"+formats[i])))
        commands=extra if isinstance(extra,list) else extra.get("runs",extra.get("records"))
    for v in (old,new):
        flag=int(v==old)
        if i in formats:
            if i=="A-056":
                require(m[v]["tb_trigger"]==[flag]*3)
            if i=="A-077":
                require(m[("old_" if flag else "fixed_")+v]["tree_borrows_release_trigger_exits"]==[flag]*3)
            if i=="A-064":
                require(m["endpoints"][v]["tree_borrows_release_trigger"]["exits"]==[flag]*3)
            if i=="A-014":
                require(v in m["primary_result"])
            for rnd in (1,2,3):
                row=single(r for r in commands if "-tb-" in r["tag"] and r["tag"].endswith("-"+v+"-trigger-run"+str(rnd)))
                require(row["exit"]==flag)
                check_log(row["tag"]+".log", old_flag=bool(flag))
            continue
        if i=="A-037":
            runs=m["published_release_results"][v]["tb_release_trigger"]
        elif i=="A-026":
            runs=[r["v"+v] for r in m["tree_borrows_regression"]["repeats"]]
        elif i=="A-027":
            runs=m["neutral_trigger"][v]
        elif i=="A-030":
            runs=m["primary_tree_borrows_regression"][v]
        elif i=="A-095":
            runs=m["same_trigger_tree_borrows_differential"][v]["runs"]
        else:
            raise ValueError("unknown format")
        require(len(runs)==3)
        for r in runs:
            require(r.get("exit_code",r.get("exit"))==flag)
            check_log(r["log"],r.get("sha256",r.get("log_sha256")),bool(flag))
            if i=="A-037":
                require(r["result"]==("target_UB" if flag else "pass"))
            if i in ("A-026","A-030","A-095"):
                k={"A-026":"ub_diagnostic_present","A-030":"actual_miri_ub","A-095":"undefined_behavior"}[i]
                require(bool(r.get(k))==bool(flag))
    require(len(paths)==6)
    return [("main","TB",3,"normal",3)],len(paths),len(hashes),"",digest(z.read(source))


def collect(stage):
    work=[r["a_id"] for r in q.table(q.EX/"bulk/queue.csv") if r["stage"]=="P5."+stage]
    require(len(work)==len(set(work))==10)
    eps=q.unique(q.table(q.E/"data/endpoints.csv"))
    checked,history=[],[]
    for i in work:
        ep=eps[i]
        doc,raw,pin=q.evidence(ep)
        key,z,counts=views(ep,doc,raw)
        routine=selected if key=="ART-0037" else matrix
        records,n,h,c,source=routine(ep,doc,key,z)
        history.extend(q.report(i,records,"5"+stage))
        checked.append(dict(a_id=i,old=ep["version"],reference=ep["reference_endpoint"],
                            index_sha256=pin,verified_objects=len(raw),archive=key,record_sha256=source,
                            **counts,records_checked=n,distinct_logs=h,separate_normal_rows=c,archived_targets=len(records)))
    print("P5."+stage,len(checked),"IDs,",sum(r["records_checked"] for r in checked),"records,",len(history),"historical targets.")
    return q.data_files(checked,history,[])


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write",action="store_true")
    parser.add_argument("--stage",choices=["17","18"],default="17")
    args=parser.parse_args()
    folder=HERE if args.stage=="17" else HERE.parent/"q3b"
    q.save_or_check(folder,collect(args.stage),args.write)
