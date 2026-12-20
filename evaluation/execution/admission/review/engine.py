"""Versioned admission rules. Only evaluate records from the evaluator-owned evidence store."""
from pathlib import Path
import sys
import re
from collections import defaultdict
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from common import BASE, EX, OLD, VERSION, IDS, PILOTS, SIX, load, keyed, require, fingerprint

IDENTITY=("a_id","case_id","track","source_sha256","reference_sha256","isolation_group")
ROLES={"target","compile_target","private_regression","legal_control","supplemental","profile_probe"}


def valid_hash(x):
    return isinstance(x,str) and bool(re.fullmatch("[0-9a-f]{64}",x)) and x!="0"*64


def profiles(i):
    if i in ("A-062","A-074"):
        return ["debug","release"]
    return ["baseline"]


def projection(r):
    return fingerprint({k:v for k,v in r.items() if k not in ("decision_digest","projection_sha256")})


def configuration(i,cfg,env):
    active=env["profile"]
    features=sorted(env["features"])
    default=env["default_features"]
    require(type(default)==bool and active and len(set(features))==len(features),"feature declaration")
    if cfg=="debug":require(active in ("debug","dev"),"debug label mismatch")
    if cfg=="release":require(active=="release","release label mismatch")
    if i in ("A-119","A-075"):
        require(cfg=="baseline" and not default and features==(["std"] if i=="A-075" else []),
                "compile feature policy")
    if i=="A-074":require(not default and not features,"A-074 feature mismatch")
    if i=="A-062":require(default and features==["bytes","cstr","default","osstr","path"],"A-062 features")
    return dict(profile=active,features=features,default_features=default)


def bind(t,scenes,version):
    return dict(version=version,**{k:t[k] for k in IDENTITY},scenario_sha256=fingerprint(scenes))


def registry(tasks,scenes,version):
    ids=keyed(tasks)
    keyed(tasks,"case_id")
    if version=="demo":
        require(all(re.fullmatch("DEMO[0-9]+",k) for k in ids),"mixed demonstration")
    else:
        require(version==VERSION and ids.keys()==IDS,"version or roster")
        old=keyed(OLD/"tasks.csv",ids=IDS)
        for i,r in ids.items():
            require(all(r[k]==old[i][k] for k in IDENTITY+("split_group","version","reference_endpoint","crate")),i)
        expected=keyed(OLD/"scenarios.csv","scenario_id")
        observed=keyed(scenes,"scenario_id")
        if observed.keys()!=expected.keys():
            for area,origin in [("behavior","p59_history"),("coverage","p59_regression")]:
                for x in load(BASE/"extension"/area/"new_scenarios.csv"):
                    require(x["scenario_id"] not in expected,"duplicate addition")
                    expected[x["scenario_id"]]=dict(x,origin=origin,task_id="",scoring="no",
                        evidence="admission/extension/"+area+"/"+x["evidence"])
        require(observed==expected,"unexpected source scenario or changed provenance")
        require(all(str(sum(x["a_id"]==i for x in scenes))==str(row["known_scenarios"])
                    for i,row in ids.items()),"changed scenario count")
    by={i:{} for i in ids}
    for sid,s in keyed(scenes,"scenario_id").items():
        i=s["a_id"]
        require(i in ids and sid.startswith(i+"-") and s["role"] in ROLES,"scenario identity")
        if s["role"] in {"target","compile_target"}:
            require((s["role"]=="target")==(ids[i]["track"]=="runtime"),"track change")
        by[i][sid]=s
    return ids,by


def check_profile(record, cfg, packet, expected, pins):
    def claim(h):
        require(valid_hash(h) and h not in pins, "invalid or reused evidence")
        pins.add(h)
    require(packet["configuration"]==cfg and packet["validated"] is True, "configuration not validated")
    require(configuration(record["a_id"],cfg,packet["effective"])==packet["effective"],"effective config")
    claim(packet["technical_sha256"])
    require(valid_hash(packet["environment_sha256"]),"invalid environment")
    b=packet["binding"]
    for key in ("tree","patch","graph","compiled_tree","receipt_patch"):
        require(valid_hash(b[key]),"binding digest")
    require(b["tree"]==b["compiled_tree"] and b["patch"]==b["receipt_patch"],"working copy mismatch")
    require(set(packet["observations"])==set(expected),"receipt coverage")
    for sid,x in packet["observations"].items():
        require((x["a_id"],x["scenario_id"],x["configuration"])==(record["a_id"],sid,cfg),"wrong observation")
        require(x["technical_sha256"]==packet["technical_sha256"] and
                x["contract_sha256"]==expected[sid] and valid_hash(x["contract_sha256"]),"contract changed")
        require(all(x[k]==b[k] for k in ("tree","patch","graph")),"source drift")
        for side,field in (("old","source_sha256"),("reference","reference_sha256")):
            part=x[side]
            require(part["archive_sha256"]==record[field] and part["side"]==side and
                    part["verified"] is True and part["infrastructure_failure"] is False and
                    part["environment_sha256"]==packet["environment_sha256"],"endpoint/configuration mismatch")
            claim(part["receipt_sha256"])
            claim(part["evidence_sha256"])


def resolve(tasks,scenes,records,version=VERSION):
    rows,local=registry(tasks,scenes,version)
    stamped=keyed(records)
    require(stamped.keys()<=rows.keys(),"foreign decision")
    reserved=set()
    proposed=defaultdict(set)
    if version==VERSION:
        for entry in load(BASE/"scope/scenarios.csv"):
            if entry["proposed_required"]=="1":
                proposed[entry["a_id"]].add(entry["scenario_id"])
    for i,r in stamped.items():
        require(all(r.get(k)==v for k,v in bind(rows[i],local[i],version).items()),"signed identity or scope drift")
        require(r.get("projection_sha256")==projection(r),"signed projection changed")
        require(r["signed_off"] is True and r["method_tuning"] in ("unknown","used","unused")
                and r["decision"] in {"hold","admit","merge","development","exclude"},"decision")
        require(all(valid_hash(r.get(key)) for key in ("reviewer_digest","reason_digest","decision_digest")),
                "missing reviewer or decision evidence")
        require(r["decision_digest"] not in reserved,"duplicate decision evidence")
        reserved.add(r["decision_digest"])
    results={i:stamped.get(i,{}).get("decision","hold") for i in rows}
    owners={}
    for i,r in stamped.items():
        if results[i] not in {"admit","merge"}:continue
        peers=[j for j,x in rows.items() if x["isolation_group"]==r["isolation_group"]]
        require(r["group_cleared"] is True and all(stamped.get(j,{}).get("method_tuning")=="unused"
                and results[j]!="development" for j in peers),"uncleared group")
        require(set(r["gates"])==set(SIX),"missing gate")
        for evidence in r["gates"].values():
            h=evidence["sha256"]
            require(evidence["pass"] is True and valid_hash(h) and h not in reserved,"invalid gate")
            reserved.add(h)
        owner=r["task_id"]
        require(results.get(owner)=="admit" and (owner==i)==(results[i]=="admit"),"bad representative")
        require(all(r[k]==stamped[owner][k] for k in ("track","isolation_group","objective_sha256")),
                "cross-scope merger")
        require(valid_hash(r["objective_sha256"]) and
                owners.setdefault(r["objective_sha256"],owner)==owner,"duplicate objective")
        require(r["members"]==sorted(j for j,d in stamped.items() if results[j] in {"admit","merge"}
                and d["task_id"]==owner),"unconfirmed merger")
        req=r["requirements"]
        require(req and set(req)<=local[i].keys() and proposed[i]<=set(req),"scope missing")
        required_role="target" if r["track"]=="runtime" else "compile_target"
        required_roles={required_role,"legal_control","private_regression"}
        require(all(s in req for s,x in local[i].items() if x["role"]==required_role),"target omitted")
        configs=defaultdict(dict)
        for sid,per in req.items():
            require(isinstance(per,dict) and per,"empty configuration")
            if i in PILOTS and sid in proposed[i]:
                require(set(per)==set(profiles(i)),"pilot configuration missing")
            for cfg,h in per.items():
                require(re.fullmatch("[a-zA-Z0-9._-]+",cfg) and valid_hash(h),"invalid configuration or contract")
                configs[cfg][sid]=h
        require(set(configs)==set(r["profiles"]),"profile drift")
        require(len({p["environment_sha256"] for p in r["profiles"].values()})==len(configs),"pooled environments")
        require(len({p["binding"]["patch"] for p in r["profiles"].values()})==1,"different patches")
        for cfg,required in configs.items():
            require(required_roles<={local[i][s]["role"] for s in required},"incomplete evidence per configuration")
            check_profile(r,cfg,r["profiles"][cfg],required,reserved)
    output=[]; score=[]; selected={}
    for i,t in sorted(rows.items()):
        d=results[i]
        r=stamped.get(i,{})
        master=r["task_id"] if d in {"admit","merge"} else ""
        if master:
            for sid in r["requirements"]:selected[sid]=master
        output.append(dict(t,decision=d,task_id=master,review_digest=r.get("decision_digest","")))
        if d=="admit":
            score.append(dict(task_id=i,track=t["track"],isolation_group=t["isolation_group"],
                members=" ".join(r["members"]),objective_sha256=r["objective_sha256"],
                required=" ".join(sorted(s for m in r["members"] for s in stamped[m]["requirements"]))))
    obs=[dict(s,scoring="yes" if s["scenario_id"] in selected else "no",task_id=selected.get(s["scenario_id"],""))
         for s in sorted(scenes,key=lambda x:x["scenario_id"])]
    return output,obs,score
