"""Read published records only. Keep UB evidence, reference results and normal clients separate."""
from pathlib import Path
import sys, json, csv, io, hashlib, argparse, collections, re

HERE = Path(__file__).resolve().parent
EX = HERE.parent
R = EX / "repair"
sys.path.insert(0, str(R))
from fr_core import mark, validate, valid, check

PINS = {83: "1ca72a8c50c0f5567d5e713df8ec57fb6d9aad35f8de3301c2cb4554445bbd25",
        88: "ec448fcaa6fc8114df1974747864f84a5d1127db878296405185393abdb82a30"}

def read_csv(p):
    with p.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def indexed(rows, key="a_id"):
    result = {r[key]: r for r in rows}
    check(len(rows)==len(result), "duplicate " + key)
    return result

def data(n, name):
    p = R / ("P5."+str(n)) / name
    return read_csv(p) if name.endswith(".csv") else json.loads(p.read_bytes())

def frozen(n):
    tasks=data(n,"suite.json")["tasks"]
    check(mark(tasks)==PINS[n], "suite pin mismatch")
    for t in tasks:
        validate(t)
    return indexed(tasks)

def json_bytes(obj):
    return (json.dumps(obj, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False)+"\n").encode()

def csv_bytes(rows):
    s = io.StringIO(newline="")
    writer = csv.DictWriter(s, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    for r in rows:
        check(set(r)==set(rows[0]),"nonuniform table")
        writer.writerow(r)
    return s.getvalue().encode("utf-8-sig")

def publish(files, create=False, base=HERE):
    for name,obj in files.items():
        p=base/name
        b=csv_bytes(obj) if name.endswith(".csv") else (obj if isinstance(obj,bytes) else json_bytes(obj))
        if create and not p.exists():
            p.parent.mkdir(parents=True,exist_ok=True)
            with p.open("xb") as f:
                f.write(b)
        check(not p.is_symlink() and p.read_bytes()==b,"different artifact "+name)

def settings():
    p=argparse.ArgumentParser()
    p.add_argument("--create", action="store_true",help="Write only missing reports.")
    return p.parse_args()

def baseline():
    paired, all_rows=frozen(83),frozen(88)
    check(all(i in all_rows and t==all_rows[i] for i,t in paired.items()),"changed tasks")
    pending=indexed(data(84,"cases.csv"))
    check(set(pending)==set(all_rows)-set(paired),"unaccounted tasks")
    intake=indexed(data(88,"checked.csv"))
    check(set(intake)==set(all_rows),"scope mismatch")
    prior=collections.defaultdict(list)
    for row in data(74,"targets.csv"):
        for k in ("old_records","missing_process","reference_records"):
            row[k]=int(row[k])
        prior[row["a_id"]].append(row)
    normal=indexed(data(75,"cases.csv"))
    endpoints={(v["a_id"],v["side"]):v for v in data(75,"receipts.csv") if v["selected"]=="True"}
    check(len(endpoints)==2*len(all_rows),"incomplete normal controls")
    groups=collections.defaultdict(list)
    for g in data(88,"matrix.csv"):
        groups[g['a_id']].append(g)
    out={}
    for phase in (77,78,81,82,83,84,88):
        tasks=indexed(data(phase,"contracts.json"))
        records=indexed(data(phase,"controls.csv")) if phase!=88 else indexed(data(88,"early.csv"))
        goals=data(phase, "added.json" if phase<80 else "goals.json") if phase!=88 else groups
        for i,t in tasks.items():
            check(i not in out and t==all_rows[i],"overlap or wrong contract")
            c, v=records[i],intake[i]
            level=("paired" if i in paired else "original_only" if phase==84 else "archived_summary")
            check(v["calibration"]==level and v["contract"]==t["id"],"intake conflict")
            for side in ("old","reference"):
                a=endpoints[i,side]
                check(a["source_tree"]==t[side] and a["outcome"]=="match" and
                      a["receipt"]==normal[i][side+"_receipt"], "normal behavior evidence")
            evidence=goals.get(i) or prior[i]
            check(len(evidence)==int(v["goals"]) and len(indexed(evidence,"goal"))==len(evidence),
                  "goal mismatch "+i)
            required={q["slot"]:q["binding"] for q in t["requirements"] if q["kind"]=="target"}
            checked=set()
            for g in evidence:
                cfg=g["configurations"].split()
                check(g["a_id"]==i and cfg and len(set(cfg))==len(cfg),"ambiguous identity")
                if phase!=88:
                    check(g["old_records"]>=len(cfg) and valid(g["receipt"]) and
                          set(cfg)-set(g.get("old_panic_profiles",[])), "missing original diagnostics")
                    if i in paired:
                        check(g["reference"]=="normal" and g["reference_records"]>=len(cfg)
                              and not g["missing_process"], "unverified positive pair")
                for p in cfg:
                    slot=g["goal"]+"/"+p
                    check(slot in required and slot not in checked,"unknown or repeated configuration")
                    if phase!=88:
                        label="original_evaluation" if phase==84 else "original_goal"
                        check(mark([label,g,p])==required[slot],"wrong evidence for "+i)
                    checked.add(slot)
            check(set(required)==checked and len(checked)==int(v["target_checks"]),"incomplete comparison")
            if i in paired:
                check(c["calibrated"]=="True" and c["reference"]=="pass" and c["original"]=="failed_target"
                      and c["contract"]==t["id"] and valid(c["evidence"]), "not calibrated")
            elif phase==84:
                check(c["old"]=="failed_target" and c["positive_control_available"]=="False" and
                      c["contract"]==t["id"] and valid(c["proof"]), "invalid negative control")
            else:
                check(phase==88 and c["old_raw_runtime_receipts"]=="0" and
                      all(g["process_logs_verified"]=="0" for g in evidence),"unverified summaries")
            out[i]=dict(a_id=i,group=t["group"],level=level,source="P5."+str(phase),
                        goals=len(evidence),profiles=len(checked),
                        original_observations=sum(int(q["old_records"]) for q in evidence) if phase!=88 else "",
                        reference_passing_observations=sum(int(q["reference_records"]) for q in evidence) if i in paired else "",
                        obstacle=pending.get(i,{}).get("reference_issue",""),contract=t["id"],
                        source_pair=mark([t["old"],t["reference"]]),evidence=mark([c,evidence]))
    check(set(out)==set(all_rows),"missing archive")
    rows=[out[i] for i in sorted(out)]
    stats={}
    for key in ["paired","original_only","archived_summary","all"]:
        items=[r for r in rows if key=="all" or r["level"]==key]
        stats[key]=dict(cases=len(items),groups=len({r["group"] for r in items}),
                        goals=sum(r["goals"] for r in items),profiles=sum(r["profiles"] for r in items))
    return rows,stats

if __name__=="__main__":
    args=settings()
    rows,stats=baseline()
    publish({"P5.90/baseline.csv":rows,"P5.90/counts.json":stats},args.create)
    print(stats)
