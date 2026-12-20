"""Capture private versioned materials. Redacted records never grant sign-off on their own."""
import argparse
import json
import sys
from pathlib import Path
from engine import bind, registry, resolve, projection, configuration
from common import E, VERSION, OLD, SIX, require, load, sha, keyed, fingerprint, compare, encoded, unique_json
from crosscheck import verify
sys.path.append(str(E))
import review as evaluator

HERE=Path(__file__).resolve().parent
DEFAULT=E.parent.parent/"Miragent-A120-private/cases"


def fetch(folder,ref):
    raw=evaluator.private_file(folder,ref["file"]).read_bytes()
    require(sha(raw)==ref["sha256"],"altered evidence")
    return json.loads(raw,object_pairs_hook=unique_json),sha(raw)


def contract(technical,sid,role):
    if role in ("legal_control","private_regression"):
        key="legal_controls" if role=="legal_control" else "hidden_regressions"
        hit=[x for x in technical[key] if x["scenario_id"]==sid]
        require(len(hit)==1,"nonunique behavior receipt")
        return fingerprint(hit[0]["assertion"]),hit[0]["receipt"]["sha256"]
    return fingerprint(dict(goal=technical["goal"],outcomes=technical["allowed_outcomes"],scenario=sid,
                            rules=technical["outcome_rules"],rejection=technical["rejection_rule"])),None


def profile(folder,obj,raw,gates,cfg,source,scenes):
    entry=obj["profiles"][cfg]
    technical,h=fetch(folder,entry["record"])
    require(technical["review"]["reviewer"]==obj["reviewer"] and
            technical["configuration"]==cfg and technical["candidate_version"]==VERSION,"technical authority")
    evaluator.validate(source,technical,folder)
    env=fingerprint(technical["environment"])
    need={sid:settings[cfg] for sid,settings in raw["requirements"].items() if cfg in settings}
    require(need and set(need)==set(entry["observations"]),"configuration not completely observed")
    require(gates["g3_pair"]["technical"][cfg]==h and
            gates["g3_pair"]["environments"][cfg]==env,"unapproved configuration")
    permitted=gates["g5_binding"]["bindings"][cfg]
    b={k:permitted[k] for k in ("tree","compiled_tree","patch","receipt_patch","graph")}
    require(set(technical["endpoint_evidence"])==set(need),"original evidence scope")
    pairs={}
    for sid,judgment in need.items():
        expected,test_receipt=contract(technical,sid,scenes[sid]["role"])
        require(judgment==expected,"scope contract mismatch")
        x=dict(a_id=raw["a_id"],configuration=cfg,scenario_id=sid,technical_sha256=h,
               contract_sha256=judgment,**{k:b[k] for k in ("tree","patch","graph")})
        for side,digest in (("old","source_sha256"),("reference","reference_sha256")):
            obs,ref=fetch(folder,entry["observations"][sid][side])
            require(all(obs[k]==x[k] for k in ("a_id","configuration","scenario_id",
                 "technical_sha256","contract_sha256","tree","patch","graph")) and
                 obs["version"]==VERSION and obs["case_id"]==source["case_id"] and obs["side"]==side and
                 obs["archive_sha256"]==raw[digest] and obs["environment_sha256"]==env,"receipt drift")
            if test_receipt:require(obs["evaluation_receipt_sha256"]==test_receipt,"wrong test")
            primary=evaluator.artifact(folder,technical["endpoint_evidence"][sid][side])
            require(primary==obs["evidence_sha256"],"different original endpoint evidence")
            x[side]=dict(side=side,receipt_sha256=ref,evidence_sha256=primary,archive_sha256=obs["archive_sha256"],
                         environment_sha256=env,verified=obs["verified"],infrastructure_failure=obs["infrastructure_failure"])
        pairs[sid]=x
    return dict(configuration=cfg,effective=configuration(raw["a_id"],cfg,technical["environment"]),
                technical_sha256=h,environment_sha256=env,validated=True,
                binding=b,observations=pairs)


def record(folder,task,scenes,source):
    content=evaluator.private_file(folder,"decision.json").read_bytes()
    obj=json.loads(content,object_pairs_hook=unique_json)
    identity=bind(task,scenes,VERSION)
    require(all(obj.get(k)==v for k,v in identity.items()),"different case, version or scene set")
    require(obj["signed_off"] is True and evaluator.nonempty(obj["reviewer"]) and
            evaluator.nonempty(obj["reason"]),"incomplete decision")
    raw=dict(identity,decision=obj["decision"],signed_off=True,decision_digest=sha(content),
             reviewer_digest=fingerprint(obj["reviewer"]),reason_digest=fingerprint(obj["reason"]),
             method_tuning=obj["method_tuning"])
    raw["projection_sha256"]=obj["projection_sha256"]
    if raw["decision"] not in {"admit","merge"}:
        require(raw["projection_sha256"]==projection(raw),"changed decision")
        return raw
    raw.update({k:obj[k] for k in ("group_cleared","task_id","members","objective_sha256","requirements")})
    require(set(obj["gates"])==set(SIX),"approval gates")
    raw["gates"]={}
    gate_map={}
    for name,ref in obj["gates"].items():
        doc,h=fetch(folder,ref)
        require(all(doc[k]==v for k,v in identity.items()) and doc["gate"]==name and
                doc["reviewer"]==obj["reviewer"] and evaluator.nonempty(doc["basis"]),"unbound gate")
        raw["gates"][name]={"pass":doc["pass"],"sha256":h}
        gate_map[name]=doc
    require(all(gate_map["g1_scope"][k]==obj[k] for k in ("requirements","members","objective_sha256","task_id")),
            "different signed scope")
    require(set(obj["profiles"])==set(gate_map["g3_pair"]["technical"])==
            set(gate_map["g3_pair"]["environments"])==set(gate_map["g5_binding"]["bindings"]),"wrong configuration")
    raw["profiles"]={cfg:profile(folder,obj,raw,gate_map,cfg,source,scenes) for cfg in obj["profiles"]}
    require(raw["projection_sha256"]==projection(raw),"changed signed projection")
    return raw


def capture(root,tasks,scenes):
    require(root.is_dir() and not root.is_symlink() and E.parent not in root.resolve().parents,
            "evaluator-owned directory required")
    roster,by=registry(tasks,scenes,VERSION)
    source=keyed(evaluator.rows("cases.jsonl"))
    decisions=[]; pending=[]
    for i,t in sorted(roster.items()):
        folder=root/i
        require(folder.is_dir() and not folder.is_symlink() and (folder/"index.json").is_file(),i)
        for name in ("decision.json","record.json"):
            require(not (folder/name).is_symlink(),"indirect evidence")
        if (folder/"decision.json").is_file():
            decisions.append(record(folder,t,by[i],source[i]))
        elif (folder/"record.json").exists():
            pending.append(i)
    result=resolve(tasks,scenes,decisions)
    totals=verify(tasks,scenes,decisions,result,VERSION)
    return dict(version=VERSION,indexed_cases=len(tasks),source="private_case_directories",
                validator_sha256=sha((E/"review.py").read_bytes()),unsigned=pending,
                catalog_sha256=fingerprint([tasks,scenes]),records=decisions,independent=totals)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--private",type=Path,default=DEFAULT)
    p.add_argument("--create",action="store_true")
    args=p.parse_args()
    scan=capture(args.private,load(OLD/"tasks.csv"),load(OLD/"scenarios.csv"))
    compare({HERE/"checkpoint.json":encoded(scan)},args.create)
    print("P5.8 preliminary scan; rescan after scope changes.",scan["independent"])

