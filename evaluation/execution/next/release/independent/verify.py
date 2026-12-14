"""Read-only cross-check for v1-candidate.2. No import from the builder, policy or private stores."""
import argparse
import csv
from collections import Counter, defaultdict
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
EV = HERE.parents[3]
OLD = "execution/p5/v1-candidate.1/"
NEXT = "execution/next/"
NEW = NEXT+"v1-candidate.2/"
IDS = {f"A-{n:03}" for n in range(1,121)}
COMPILE = {"A-075","A-078","A-082","A-119"}
PINS = {
    "data/cases.jsonl": "c04e6a48a3be5201ea14c9cd7b624f58981a687d3d9ea9036faa81f1c1412ef1",
    "data/endpoints.csv": "3a176ec829a8d0058382536123f491536f3ce87cc88691cbad47545b685ede33",
    OLD+"tasks.csv": "dfb84ebacabc105ebc1753ad37429d01c651ecdfee92ea1c61a5f1f40f08e39f",
    OLD+"scenarios.csv": "5bdd6185ab52ea1101cd888d83ff23093ad7366ff64bfd68f5762db0c99c1d3f",
    "execution/p5/lineage/assignments.csv": "04810d45a2e508ab5954b2375d54951789ae0aabe492e22495c1284fc53b03bd",
    "execution/p5/lineage/pairs.csv": "962faa620b18f84f1666dd942290b8f5e1e5937976f0b7d05ce666a93feff5ec",
}
# Counts are per distinct logical check, regardless of configurations or repetitions.
WAVES = {
    "pilots/compile": ("p52_compile",4),
    "priority/normal": ("p53_normal",9),
    "priority/compat": ("p53_compat",6),
    "remaining/coverage": ("p54_coverage",4),
}
HELD = "A-036-P53-C"
STATUS_CHANGES = {"A-036":"阻塞","A-067":"待复核"}


def check(cond, label):
    if not cond:
        raise ValueError(label)


def sha(raw):
    return sha256(raw).hexdigest()


def unique_fields(pairs):
    d=dict(pairs)
    check(len(d)==len(pairs),"duplicate JSON field")
    return d


def keyed(rows, key="a_id", ids=None):
    d={r[key]:r for r in rows}
    check(len(d)==len(rows) and all(k.strip() and k.strip()==k for k in d),"missing or duplicate "+key)
    check(ids is None or set(d)==ids,"scope mismatch for "+key)
    return d


class Files:
    def __init__(self):
        self.hashes={}

    def read(self,name):
        path=EV/name
        check(path.resolve()==path and EV in path.parents,"unexpected path")
        b=path.read_bytes()
        h=sha(b)
        check(self.hashes.setdefault(name,h)==h and PINS.get(name,h)==h,"identity drift: "+name)
        return b.decode("utf-8-sig")

    def obj(self,name):
        s=self.read(name)
        if name.endswith(".jsonl"):
            return [json.loads(x,object_pairs_hook=unique_fields) for x in s.splitlines()]
        return json.loads(s,object_pairs_hook=unique_fields)

    def table(self,name,fields=("a_id",)):
        rows=csv.reader(StringIO(self.read(name),newline=""),strict=True)
        header=next(rows,[])
        check(header and len(header)==len(set(header)) and all(header)
              and set(fields)<=set(header),"bad columns: "+name)
        out=[]
        for row in rows:
            check(len(row)==len(header),"ragged table: "+name)
            out.append(dict(zip(header,row)))
        return out


def components(cases,extra=()):
    """Build the group map directly from original metadata. Name a component by its first ID."""
    owner={cid:cid for cid in cases}
    def root(x):
        while owner[x]!=x:
            x=owner[x]
        return x
    def link(i,j):
        a,b=sorted((root(i),root(j)))
        owner[b]=a
    lookup={}
    for i,c in cases.items():
        keys=[(k,c[k]) for k in ("source_sha256","crate","repository")]
        keys.extend(("fix",value) for value in c["fix_commits"])
        for pair in keys:
            if pair[1]:
                link(i,lookup.setdefault(pair,i))
    for i,j in extra:
        link(i,j)
    return {i:root(i) for i in cases}


def inventory(files):
    cases=keyed(files.obj("data/cases.jsonl"),ids=IDS)
    ep=keyed(files.table("data/endpoints.csv"),ids=IDS)
    old=keyed(files.table(OLD+"tasks.csv"),ids=IDS)
    mappings=keyed(files.table("execution/p5/lineage/assignments.csv"),ids=IDS)
    pairs=files.table("execution/p5/lineage/pairs.csv",("left","right","isolation_link"))
    added=[(r["left"],r["right"]) for r in pairs if r["linked_in_p4_rebuild"]=="0" and
           r["same_package_repo"]=="1" and r["isolation_link"]=="1"]
    check(added==[("A-067","A-118")],"unexpected additional lineage")
    split=components(cases)
    groups=components(cases,added)
    check(len(set(split.values()))==110 and len(set(groups.values()))==109,"group count")
    check(Counter(Counter(groups.values()).values())=={1:101,2:5,3:3},"group sizes")
    usage=keyed(files.table(NEXT+"remaining/groups/usage.csv"),ids=IDS)
    check(len({c["case_id"] for c in cases.values()})==120,"case_id collision")
    for i,c in cases.items():
        for field in ("case_id","source_sha256","version","reference_endpoint","crate"):
            check(c[field]==ep[i][field]==old[i][field],i+" endpoint identity")
        check(ep[i]["reference_sha256"]==old[i]["reference_sha256"],i+" reference bytes")
        check(c["track"]==old[i]["track"]==("compile" if i in COMPILE else "runtime"),i+" track")
        check(c["split_group"]==split[i]==mappings[i]["split_group"]==old[i]["split_group"],i+" split")
        check(groups[i]==mappings[i]["isolation_group"]==old[i]["isolation_group"]==
              usage[i]["isolation_group"],i+" isolation")
        check(usage[i]["cleared_for_evaluation"]=="no" and usage[i]["method_tuning"]=="unknown",
              i+" changed method-use evidence")
    return cases,old,ep,groups


def endpoint(row,ep):
    i=row["a_id"]
    side=row["side"]
    check(side in {"old","reference","projection"} and i in ep,"unknown endpoint")
    version,archive=("reference_endpoint","reference_sha256") if side=="reference" else ("version","source_sha256")
    check(row["version"]==ep[i][version] and row["archive_sha256"]==ep[i][archive]
          and row.get("case_id",ep[i]["case_id"])==ep[i]["case_id"],i+" endpoint mismatch")
    for k in ("lock_sha256","manifest_sha256"):
        check(re.fullmatch("[0-9a-f]{64}",row[k]),i+" bad digest")


def phases(row):
    if "exit_codes" in row:
        return row["exit_codes"]
    pp=row["stages"] if "stages" in row else row["phases"]
    check([p.get("stage",p.get("phase")) for p in pp]==["metadata","check","miri"],"wrong receipt stages")
    return [p.get("code",p.get("exit_code")) for p in pp]


def pilot_repeats(files,ep,old_scenarios):
    doc=files.obj(NEXT+"pilots/runtime/receipts.json")
    check(doc["approvals"]==doc["target_runs"]==0,"pilot changed")
    expected={(cid+"-"+control,profile,side) for cid in ("A-062","A-074")
              for control in ("P1","P2") for profile in ("dev","release")
              for side in (("old","reference","projection") if cid=="A-062" else ("old","reference"))}
    seen=set()
    for x in doc["rows"]:
        endpoint(x,ep)
        key=x["scenario_id"],x["profile"],x["side"]
        check(key in expected and key not in seen and
              old_scenarios[x["scenario_id"]]["a_id"]==x["a_id"],"pilot repeat")
        check(phases(x)==[0,0,0] and x["stages"][-1]["output_matched"] is True,"old check not confirmed")
        check((x["subject_tree_sha256"]==x["upstream_tree_sha256"])==(x["side"]!="projection"),
              "pilot projection mixed with original")
        seen.add(key)
    check(seen==expected,"pilot endpoint missing")
    return len(seen)


def receipt_wave(files,folder,rows,ep):
    """Compare raw per-side decisions to the separate logical inventory."""
    raw=files.obj(NEXT+folder+"/receipts.json")
    repeats=raw if isinstance(raw,list) else [raw]
    check(len(repeats)==(2 if folder=="remaining/coverage" else 1),"wrong repetitions")
    inventory=keyed(rows,"scenario_id")
    expected={(r["scenario_id"],p,s) for r in rows for p in (["dev","release"] if r["a_id"]=="A-117" else ["dev"])
              for s in ("old","reference")}
    controls=defaultdict(set)
    unique_checks=set()
    compile_ids={(r["a_id"],r["role"]):r["scenario_id"] for r in rows}
    failed=set()
    for doc in repeats:
        check(doc.get("target_runs",0)==0 and doc.get("approved",False) is False
              and doc.get("decision","hold")=="hold","unexpected target or approval")
        seen=set()
        for r in doc["rows"]:
            endpoint(r,ep)
            i=r["a_id"]
            if folder=="pilots/compile":
                sid=compile_ids[i,r["role"]]
            else:
                sid=r["scenario_id"]
            key=sid,r.get("profile",doc.get("profile")),r["side"]
            check(key in expected and key not in seen and inventory[sid]["a_id"]==i,"wrong receipt identity")
            seen.add(key)
            different=(sid==HELD and r["side"]=="reference")
            check(r["matched"] is (not different) and phases(r)==([0,0,101] if different else [0,0,0]),
                  "unexpected legal outcome "+sid)
            if different:
                failed.add(sid)
            role=("legal_control" if folder=="remaining/coverage" else
                  r["role"] if folder=="pilots/compile" else "private_regression")
            check(inventory[sid]["role"]==role,"wrong logical role")
            control=r.get("control_sha256",r.get("test_sha256",r.get("client_sha256")))
            check(isinstance(control,str) and re.fullmatch("[0-9a-f]{64}",control),"client digest")
            controls[sid].add(control)
            if folder=="priority/normal":
                check(len(r["runs"])==2 and doc["phase_order"]==["metadata","check","miri"],"rerun receipt")
                refs=[x["receipt_sha256"] for x in r["runs"]]
            elif folder=="priority/compat":
                check(bool(r["repeat_sha256"])==(sid!=HELD),"quarantined pair repetition")
                refs=[r["receipt_sha256"]]+([r["repeat_sha256"]] if sid!=HELD else [])
            else:
                refs=[]
            for h in refs:
                check(h not in unique_checks and re.fullmatch("[0-9a-f]{64}",h),"duplicate run receipt")
                unique_checks.add(h)
        check(expected==seen,"missing endpoint")
    check(all(len(p)==1 for p in controls.values()), "different clients within pair")
    check(len({next(iter(v)) for v in controls.values()})==len(rows),"reused logical client")
    for sid,r in inventory.items():
        expected_result="old_matched_reference_assertion_mismatch" if sid in failed else "matched"
        check(r["observations"]==expected_result and r["evidence"]=="receipts.json","outcome drift")
    return len(expected),len(failed)


def registered(files,ep):
    prior=keyed(files.table(OLD+"scenarios.csv"),"scenario_id")
    prior_count=len(prior)
    pilot=pilot_repeats(files,ep,prior)
    failures=0
    runs=0
    for folder,(origin,count) in WAVES.items():
        rows=files.table(NEXT+folder+"/new_scenarios.csv")
        check(len(rows)==count,"batch "+folder)
        n,bad=receipt_wave(files,folder,rows,ep)
        runs+=n
        failures+=bad
        for x in rows:
            sid=x["scenario_id"]
            check(sid not in prior and sid.startswith(x["a_id"]+"-"),"duplicate or reused ID")
            prior[sid]=dict(x,origin=origin,evidence="next/"+folder+"/"+x["evidence"],scoring="no")
    check((prior_count,len(prior),runs,failures)==(50,73,48,1),"receipt totals")
    known=Counter(r["a_id"] for r in prior.values())
    qualified={x["a_id"] for x in prior.values() if x["role"]=="legal_control" and x["observations"]=="matched"}
    check(len(known)==26 and len(qualified)==23 and "A-036" in qualified, "control coverage")
    return prior,known,qualified,pilot


def derive_status(files,old):
    expected={i:r["status"] for i,r in old.items()}
    check(expected["A-036"]=="待复核" and expected["A-067"]=="阻塞","prior status")
    compat=keyed(files.table(NEXT+"priority/compat/cases.csv"))
    check(compat["A-036"]["status"]=="阻塞" and compat["A-036"]["decision"]=="hold","A-036 not quarantined")
    deps=files.table(NEXT+"remaining/dependencies/views.csv")
    success=[v for v in deps if v["result"]=="filtered_metadata_matched"]
    check(len(success)==2 and {(v["a_id"],v["binding"]) for v in success}==
          {("A-067","old"),("A-067","reference")},"A-067 filtered graph")
    check(all(v["tree_code"]==v["metadata_code"]=="0" and v["lock_unchanged"]=="yes" and
              v["active_registry_packages"]=="8" for v in success) and
          len({v["active_pins_digest"] for v in success})==1,"A-067 graph mismatch")
    expected.update(STATUS_CHANGES)
    return expected


def check_tables(tasks,scenarios,held,gates,old,expected,known,qualified,status):
    check(set(tasks)==set(held)==set(gates)==IDS,"case disposition")
    check(set(scenarios)==set(expected),"scenario IDs")
    for sid,r in expected.items():
        live=scenarios[sid]
        check(live.get("task_id")=="" and live.get("scoring")=="no", "assigned scenario "+sid)
        check(all(live.get(k)==v for k,v in r.items()),"scenario drift "+sid)
    check(scenarios[HELD]["observations"]=="old_matched_reference_assertion_mismatch" and
          scenarios["A-036-P3"]["observations"]=="matched","contradictory A-036 checks lost")
    frozen=set(next(iter(old.values())))-{"known_scenarios","has_legal_pair","status"}
    for i,previous in old.items():
        t=tasks[i]
        check(all(t.get(k)==previous[k] for k in frozen),i+" changed candidate identity")
        check(t["task_id"]=="" and t["decision"]==gates[i]["decision"]=="hold" and
              t["target_replay"]=="not_run",i+" task assigned without approval")
        check(t["known_scenarios"]==str(known[i]) and
              t["has_legal_pair"]==str(int(i in qualified)),i+" wrong scenario coverage")
        check(t["status"]==status[i], i+" wrong current status")
        check(held[i]["reason"].strip() and held[i]["next_step"].strip(), i+" hold incomplete")
        for r in (gates[i],held[i]):
            for key in ("status","track","decision","case_id","isolation_group","split_group"):
                if key in r:
                    check(r[key]==t[key],i+" inconsistent row")
        for k in ("g1_scope","g2_visibility","g3_pair","g4_behavior","g5_binding","g6_approval"):
            check(gates[i][k].strip(),i+" empty "+k)
        check(gates[i]["g6_approval"].strip().lower() not in
              ("approve","approved","yes","pass","通过","已批准"),i+" false approval")


def coverage(cases,groups,ids):
    return dict(cases=len(ids),source_batches=len({cases[i]["snapshot_batch"] for i in ids}),
                families=Counter(cases[i]["family"] for i in ids),
                tracks=Counter(cases[i]["track"] for i in ids),
                isolation_groups=len({groups[i] for i in ids}))


def audit(files):
    cases,old,ep,groups=inventory(files)
    scenarios,counts,matched,extra=registered(files,ep)
    status=derive_status(files,old)
    initial=files.obj(NEXT+"admission/initial.json")
    check(initial["version"]=="v1-candidate.2" and initial["indexed_cases"]==120 and
          initial["records"]==initial["unsigned"]==[],"approval evidence changed")
    tasks=keyed(files.table(NEW+"tasks.csv"),ids=IDS)
    now=keyed(files.table(NEW+"scenarios.csv"),"scenario_id")
    held=keyed(files.table(NEW+"held.csv"),ids=IDS)
    gates=keyed(files.table(NEW+"gates.csv"),ids=IDS)
    for filename in ("excluded.csv","scored.csv"):
        check(files.table(NEW+filename,())==[],filename+" must contain no decisions")
    check_tables(tasks,now,held,gates,old,scenarios,counts,matched,status)
    histogram={k:Counter(status[i] for i,c in cases.items() if c["track"]==k) for k in ("runtime","compile")}
    check(histogram=={"runtime":{"待复核":67,"阻塞":49},"compile":{"待复核":3,"阻塞":1}},"track routing")
    baseline={r["a_id"] for r in scenarios.values() if r["origin"] in ("baseline","p1_public","p3_public",
              "p4_public") and r["role"]=="legal_control" and r["observations"]=="matched"}
    check(len(baseline)==17 and matched-baseline=={"A-075","A-119","A-092","A-100","A-110","A-112"},
          "wrong newly covered candidates")
    return dict(version="v1-candidate.2",scope="published evidence and candidate tables only",verification="passed",
        signed_approvals=0,dispositions=dict(held=len(held),excluded=0,scored=0),official_denominator=None,
        by_track=histogram,status_changes=STATUS_CHANGES,historical_groups=len({r["split_group"] for r in old.values()}),
        groups=len(set(groups.values())),all_candidates=coverage(cases,groups,IDS),
        logical_scenarios=dict(total=len(now),scoring=0,origins=Counter(x["origin"] for x in now.values()),
                              roles=Counter(x["role"] for x in now.values()),coverage=coverage(cases,groups,set(counts))),
        any_matched_public_pair=coverage(cases,groups,matched),new_public_coverage=sorted(matched-baseline),
        retained_public_match_with_private_disagreement=["A-036"],
        receipts=dict(new_logical_checks=23,first_profile_pairs=24,first_endpoints=48,
                      matched_first_endpoints=47,disagreement=HELD,runtime_repeat_and_projection_rows=extra),
        sha256=files.hashes,checker_sha256=sha(Path(__file__).read_bytes()))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--create",action="store_true",help="create a new independent receipt after checks pass")
    args=parser.parse_args()
    result=audit(Files())
    raw=(json.dumps(result,indent=2,sort_keys=True,ensure_ascii=False)+"\n").encode()
    out=HERE/"receipt.json"
    check(not out.is_symlink(),"indirect output")
    if args.create:
        with out.open("xb") as f:f.write(raw)
    if out.exists():
        check(out.read_bytes()==raw,"different saved audit receipt")
    print("Independent verification passed. 120 held, 109 groups, 73 checks over 26 cases, 23 public pairs by ID.")


if __name__=="__main__":
    main()
