"""Reconcile all 99 remaining IDs and recheck cross-batch evidence without running workloads."""
from collections import defaultdict,Counter
import argparse
import json
from pathlib import Path
import sys
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/"admission"))
from policy import PREV,EXEC,check,load,csv_bytes,json_bytes,unique

def reads(folder):
    return unique(load(P/folder/"cases.csv"))


def missing():
    runtime=load(P/"dependencies/supplement.csv")
    compiled=[x for x in load(P.parent/"priority/compile/dependencies.csv") if x["origin"]=="missing"]
    pins={}
    for k,rows in [("runtime",runtime),("compile",compiled)]:
        for r in rows:
            identity=(r["crate"],r["version"],r["sha256"])
            rec=pins.setdefault(identity,dict(runtime=set(),compile=set(),routes=set()))
            if k=="runtime":
                rec[k].update(r["cases"].split("|"))
                rec["routes"].add("runtime:"+r["route"])
            else:
                rec[k].add(r["a_id"])
                direct="1" in (r["old_distance"],r["reference_distance"])
                rec["routes"].add("compile:direct" if direct else "compile:transitive")
    out=[]
    for (crate,version,h),v in pins.items():
        ids=v["runtime"]|v["compile"]
        out.append(dict(crate=crate,version=version,sha256=h,affected=len(ids),cases=" ".join(sorted(ids)),
                        tracks=" ".join(k for k in ("runtime","compile") if v[k]),routes=" ".join(sorted(v["routes"]))))
    return sorted(out,key=lambda r:(-r["affected"],r["crate"],r["version"]))


def secondary():
    primary=load(P.parent/"pilots/index.csv")+load(P.parent/"priority/index.csv")
    exclude=set(unique(primary))
    t=unique(load(PREV/"tasks.csv"))
    original=unique(load(PREV/"held.csv"))
    arch=unique(load(EXEC.parent/"data/recovered/cases.csv"))
    endpoints=unique(load(EXEC.parent/"data/endpoints.csv"))
    visible=unique(load(P/"visibility.csv"))
    usage=unique(load(P/"groups/usage.csv"))
    groups=reads("groups")
    deps=reads("dependencies")
    recovery=reads("recovery")
    coverage=reads("coverage")
    check(set(arch)==set(t)==set(usage)==set(visible)==set(original),"incomplete evidence")
    check(len(exclude)==21 and exclude<=set(t) and len(groups)==19 and len(deps)==8
          and len(recovery)==8 and len(coverage)==4,"specialized coverage")
    counts=defaultdict(Counter)
    for row in load(EXEC.parent/"data/recovered/project-views.csv"):
        counts[row["a_id"]][row["binding"]]+=1
    rows=[]
    for i in sorted(set(t)-exclude):
        a=arch[i]
        check(a["case_id"]==t[i]["case_id"]==endpoints[i]["case_id"] and
              t[i]["source_sha256"]==endpoints[i]["source_sha256"],i)
        check(a["track"]==t[i]["track"]=="runtime" and usage[i]["isolation_group"]==t[i]["isolation_group"],i)
        check(usage[i]["method_tuning"]=="unknown" and visible[i]["release"]=="held_for_review",i)
        cc=counts[i]
        check(sum(cc.values())==int(a["project_views"]) and cc["old"]==int(a["old_views"]) and
              cc["reference"]==int(a["reference_views"]),i+" archived project count")
        docs=[]
        facts=[]
        actions=[]
        for key,section in [("coverage",coverage),("recovery",recovery),("dependencies",deps),("groups",groups)]:
            if i in section:
                docs.append(key+"/cases.csv#"+i)
                facts.append(section[i]["finding"])
                actions.append(section[i]["next_step"])
        if i not in recovery and i not in deps:
            facts.append(original[i]["reason"])
            actions.append(original[i]["next_step"])
        if not cc["old"] or not cc["reference"]:phase="unpaired_project_views"
        elif not int(a["distinct_from_entries"]):phase="control_role"
        elif not int(a["fixed_arm_hashes"]):phase="reference_receipt"
        else:phase="review_behavior"
        if i in coverage:phase="legal_pair_followup"
        if i in recovery:phase="recheck_observation" if i=="A-089" else "original_evidence"
        if i in deps:phase="filtered_metadata_followup" if i=="A-067" else "project_resolution"
        prior=t[i]["status"]
        current=prior
        if i=="A-067":
            check(deps[i]["filtered_status"]=="both_matched" and prior=="阻塞","A-067 evidence changed")
            current="待复核"
        if visible[i]["priority"]=="hint":
            actions.append("审核旧版源码中可能提示答案的标记，未核实前不放行。")
        rows.append(dict(a_id=i,isolation_group=t[i]["isolation_group"],batch=t[i]["batch"],
                  prior_status=prior,status=current,decision="hold",focus=phase,
                  archive_project_views=sum(cc.values()),old_views=cc["old"],reference_views=cc["reference"],
                  distinct_control_hashes=a["distinct_from_entries"],source_priority=visible[i]["priority"],
                  finding=" ".join(facts),next_step=" ".join(actions),
                  sources=" | ".join(docs+["visibility.csv#"+i,"groups/usage.csv#"+i])))
    check(len(rows)==99 and all(x["finding"] and x["next_step"] for x in rows),"missing remaining IDs")
    return rows


def totals():
    cases=secondary()
    pins=missing()
    src={x["a_id"]:x for x in map(json.loads,(EXEC.parent/"data/cases.jsonl").read_text().splitlines())}
    old={x["a_id"] for x in load(PREV/"tasks.csv") if x["has_legal_pair"]=="1"}
    pairs=set(old)
    for sub in ["pilots/compile","remaining/coverage"]:
        pairs.update(r["a_id"] for r in load(P.parent/sub/"new_scenarios.csv")
                     if r["role"]=="legal_control" and r["observations"]=="matched")
    def distribution(ids):
        return dict(cases=len(ids),families=dict(Counter(src[i]["family"] for i in ids)),
                    source_batches=len({src[i]["snapshot_batch"] for i in ids}),
                    append_batch=sum(src[i]["snapshot_batch"]=="B20261125-248" for i in ids))
    vis=load(P/"visibility.csv")
    stats=dict(rows=len(cases),status=dict(Counter(x["status"] for x in cases)),
               focus=dict(Counter(x["focus"] for x in cases)),before=distribution(old),
               with_legal_pair=distribution(pairs),all_candidates=distribution(src),
               paired_additions=sorted(pairs-old),input_priorities=dict(Counter(x["priority"] for x in vis)),
               files=sum(int(x["files"]) for x in vis),malformed_url_fragments=sum(int(x["unparsed_urls"]) for x in vis),
               missing_union=len(pins),intersection=sum(x["tracks"]=="runtime compile" for x in pins),
               missing_pins_shared_by_cases=sum(x["affected"]>1 for x in pins),formal_admissions=0)
    check(len(pins)==147 and len(pairs)==23,"unexpected aggregation")
    return {"cases.csv":csv_bytes(cases),"missing-union.csv":csv_bytes(pins),"summary.json":json_bytes(stats)}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--create",action="store_true")
    args=p.parse_args()
    res=totals()
    for name,data in res.items():
        if args.create:
            with (P/name).open("xb") as f:f.write(data)
        check((P/name).read_bytes()==data,name)
    print("99 remaining profiles, 147 unique missing archives; public normal controls in 23/120 cases.")
