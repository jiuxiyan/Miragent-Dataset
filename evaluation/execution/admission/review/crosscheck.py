"""Independent cross-check of signed decisions, paired observations and output ownership.

It reads redacted records only. It cannot authenticate a person or grant sign-off.
"""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import BASE, OLD, VERSION, IDS, SIX, load


def ensure(ok, message):
    if not ok:
        raise ValueError(message)


def index(items, key):
    out = {}
    for row in items:
        k = row[key]
        ensure(isinstance(k, str) and k and k not in out, "malformed or duplicate "+key)
        out[k] = row
    return out


def digest(s):
    ensure(isinstance(s, str) and re.fullmatch(r"[a-f0-9]{64}", s) and int(s,16), "absent or invalid digest")
    return s


def catalog_digest(rows):
    raw = json.dumps(rows, ensure_ascii=False, sort_keys=True, separators=(",",":"), allow_nan=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


IDENTITY = ("case_id","track","source_sha256","reference_sha256","isolation_group")
TARGET = {"runtime":"target", "compile":"compile_target"}
ROLES = {"target","compile_target","legal_control","private_regression","profile_probe","supplemental"}
ELIGIBLE = {"admit","merge"}


def inventory(tasks, scenes, version):
    original = index(tasks,"a_id")
    index(tasks,"case_id")
    source = index(scenes,"scenario_id")
    by_case = {i:{} for i in original}
    for i, row in original.items():
        ensure(row["track"] in TARGET and row["isolation_group"], "invalid track or group")
        digest(row["source_sha256"])
        digest(row["reference_sha256"])
    for sid, scene in source.items():
        i = scene["a_id"]
        ensure(i in original and sid.startswith(i+"-") and scene["role"] in ROLES, "scenario owner mismatch")
        if scene["role"] in TARGET.values():
            ensure(scene["role"]==TARGET[original[i]["track"]], "scenario type mismatch")
        by_case[i][sid]=scene
    mandated=defaultdict(set)
    if version=="demo":
        ensure(all(re.fullmatch("DEMO[0-9]+",i) for i in original), "invalid synthetic identifiers")
    else:
        ensure(version==VERSION and set(original)==IDS, "production roster or version changed")
        old=index(load(OLD/"tasks.csv"),"a_id")
        ensure(set(old)==IDS, "baseline scope changed")
        for i,t in original.items():
            ensure(all(t[k]==old[i][k] for k in IDENTITY+("split_group","crate","version","reference_endpoint")),
                   "production provenance changed")
        old_s=index(load(OLD/"scenarios.csv"),"scenario_id")
        ensure(all(source.get(k)==v for k,v in old_s.items()),"previous scenario altered")
        if set(source)-set(old_s):
            delta={}
            for arm,label in (("behavior","p59_history"),("coverage","p59_regression")):
                for row in load(BASE/"extension"/arm/"new_scenarios.csv"):
                    sid=row["scenario_id"]
                    ensure(sid not in delta and sid not in old_s,"repeated addition")
                    delta[sid]={**row,"origin":label,"task_id":"","scoring":"no",
                                "evidence":"admission/extension/"+arm+"/"+row["evidence"]}
            ensure(source=={**old_s,**delta},"unregistered additional observation")
        ensure(all(int(original[k]["known_scenarios"])==len(by_case[k]) for k in original),"scenario totals")
        requirements=index(load(BASE/"scope/scenarios.csv"),"scenario_id")
        ensure(len(requirements)==24 and sum(r["proposed_required"]=="1" for r in requirements.values())==15,
               "review scope must be revalidated")
        for sid,r in requirements.items():
            i=r["a_id"]
            ensure(sid in by_case[i] and r["role"]==by_case[i][sid]["role"], "pilot scope removed or reassigned")
            if r["proposed_required"]=="1":
                mandated[i].add(sid)
    return original,source,by_case,mandated


def validate_member(r, local, proposed, proof):
    i=r["a_id"]
    ensure(r["group_cleared"] is True and set(r["gates"])==set(SIX), "unverified gates or split")
    for gate in r["gates"].values():
        ensure(gate["pass"] is True, "gate not approved")
        proof.append(digest(gate["sha256"]))
    requested=r["requirements"]
    profiles=r["profiles"]
    target=TARGET[r["track"]]
    mandatory=proposed | {sid for sid,s in local.items() if s["role"]==target}
    ensure(isinstance(requested,dict) and mandatory <= set(requested) <= set(local), "required scenarios changed")
    ensure(isinstance(profiles,dict) and profiles, "missing configuration")
    # Derive completeness from the actual per-profile observation table first.
    actual={}
    environments=set()
    patches=set()
    for cfg,p in profiles.items():
        ensure(isinstance(cfg,str) and re.fullmatch(r"[a-zA-Z0-9._-]+",cfg) and
               p["configuration"]==cfg and p["validated"] is True, "configuration identity")
        technical=digest(p["technical_sha256"])
        environment=digest(p["environment_sha256"])
        ensure(environment not in environments,'same environment pooled across configurations')
        environments.add(environment)
        proof.append(technical)
        b=p["binding"]
        binding={name:digest(b[name]) for name in ("tree","patch","graph")}
        ensure(binding["tree"]==b["compiled_tree"] and binding["patch"]==b["receipt_patch"],
               "different receipt or compiled tree")
        patches.add(binding["patch"])
        effective=p["effective"]
        profile=effective["profile"]
        f=effective["features"]
        default=effective["default_features"]
        ensure(type(default) is bool and profile and f==sorted(set(f)), "invalid feature list")
        if cfg=="debug":ensure(profile in {"debug","dev"},"wrong development mode")
        if cfg=="release":ensure(profile=="release","wrong release mode")
        if i in ("A-119","A-075"):
            ensure(cfg=="baseline" and default is False and f==(["std"] if i=="A-075" else []),"wrong feature policy")
        if i=="A-062":ensure(default and f==["bytes","cstr","default","osstr","path"],"A-062 features")
        if i=="A-074":ensure(not default and not f,"A-074 features")
        rows=p["observations"]
        ensure(isinstance(rows,dict) and set(rows)<=set(requested), "unexpected observation")
        roles={local[sid]["role"] for sid in rows}
        ensure({target,"legal_control","private_regression"}<=roles, "missing evidence for a configuration")
        for sid,x in rows.items():
            ensure((x["a_id"],x["configuration"],x["scenario_id"])==(i,cfg,sid) and
                   x["technical_sha256"]==technical, "wrong observation or configuration")
            ensure(all(x[k]==value for k,value in binding.items()), "unbound observation")
            actual[sid,cfg]=digest(x["contract_sha256"])
            for side,field in (("old","source_sha256"),("reference","reference_sha256")):
                arm=x[side]
                ensure(arm["side"]==side and arm["archive_sha256"]==r[field] and
                       arm["environment_sha256"]==environment and arm["verified"] is True and
                       arm["infrastructure_failure"] is False,"invalid endpoint or infrastructure failure")
                proof.append(digest(arm["receipt_sha256"]))
                proof.append(digest(arm["evidence_sha256"]))
    expected={}
    for sid,spec in requested.items():
        ensure(isinstance(spec,dict) and spec,"empty configuration assignment")
        if sid in proposed:
            expected_profiles={"debug","release"} if i in ("A-062","A-074") else {"baseline"}
            ensure(set(spec)==expected_profiles,"missing or pooled pilot configuration")
        for cfg,h in spec.items():
            expected[sid,cfg]=digest(h)
    ensure(len(patches)==1,"unmatched patches")
    ensure(actual==expected,"unobserved or mismatched contract")
    return len(actual)


def audit(tasks, scenes, records, outputs, version):
    original,source,by_case,proposed=inventory(tasks,scenes,version)
    signed=index(records,"a_id")
    ensure(signed.keys()<=original.keys(),"decision outside roster")
    result_rows,scene_rows,score_rows=outputs
    decisions=index(result_rows,"a_id")
    seen=index(scene_rows,"scenario_id")
    scores=index(score_rows,"task_id")
    ensure(decisions.keys()==original.keys() and seen.keys()==source.keys(),"records disappeared or added")
    groups=defaultdict(list)
    for i,t in original.items():
        groups[t["isolation_group"]].append(i)
    proof=[]
    members=defaultdict(set)
    selected={}
    observations=0
    for i,t in original.items():
        out=decisions[i]
        ensure(all(out[k]==v for k,v in t.items() if k not in {"decision","task_id","review_digest"}),
               "unreviewed case change")
        r=signed.get(i)
        d=r["decision"] if r else "hold"
        ensure(d in ELIGIBLE|{"exclude","development","hold"} and out["decision"]==d,"wrong disposition")
        if r is not None:
            ensure(r["signed_off"] is True and r["version"]==version and
                   r["method_tuning"] in {"unknown","used","unused"} and
                   all(r[k]==t[k] for k in IDENTITY),"review identity or authority")
            ensure(r["scenario_sha256"]==catalog_digest(by_case[i]),"scenario changed after decision")
            sealed={k:v for k,v in r.items() if k not in ("decision_digest","projection_sha256")}
            ensure(r["projection_sha256"]==catalog_digest(sealed),"signed projection mismatch")
            digest(r["reviewer_digest"])
            digest(r["reason_digest"])
            proof.append(digest(r["decision_digest"]))
        ensure(out["review_digest"]==(r["decision_digest"] if r else ""),"review pointer mismatch")
        if d not in ELIGIBLE:
            ensure(out["task_id"]=="","unapproved task assigned")
            continue
        group=t["isolation_group"]
        ensure(all(j in signed and signed[j]["method_tuning"]=="unused" and
                   signed[j]["decision"]!="development" for j in groups[group]),"group usage unclear or shared")
        owner=out["task_id"]
        ensure(owner in scores and owner==r["task_id"] and (owner==i)==(d=="admit"), "wrong task owner")
        score=scores[owner]
        ensure((score["track"],score["isolation_group"],score["objective_sha256"])==
               (t["track"],group,digest(r["objective_sha256"])), "merged roles, groups or objectives")
        observations+=validate_member(r,by_case[i],proposed[i],proof)
        members[owner].add(i)
        for sid in r["requirements"]:
            selected[sid]=owner
    ensure(len(set(proof))==len(proof),"reused evidence")
    ensure(set(members)==set(scores) and len({r["objective_sha256"] for r in scores.values()})==len(scores),
           "duplicate scoring or unapproved task")
    for owner,m in members.items():
        group=sorted(m)
        row=scores[owner]
        ensure(owner in m and all(signed[i]["members"]==group for i in m)
               and row["members"]==" ".join(group),"unconfirmed merge")
        expected=" ".join(sorted(s for s,k in selected.items() if k==owner))
        ensure(row["required"]==expected,"incorrect task scenario set")
    for sid,before in source.items():
        actual=seen[sid]
        ensure(all(actual[k]==v for k,v in before.items() if k not in {"task_id","scoring"}),"altered scenario")
        ensure(actual["task_id"]==selected.get(sid,"") and actual["scoring"]==("yes" if sid in selected else "no"),
               "extra or missing scored observation")
    return dict(cases=len(original),groups=len(groups),signed=len(signed),
                decisions=dict(Counter(r["decision"] for r in decisions.values())),
                scored_tasks=len(scores),scoring_scenarios=len(selected),required_configured_pairs=observations)


def verify(tasks,scenes,records,outputs,version):
    """Fail closed on inconsistent records, other data formats, or malformed fields."""
    try:
        return audit(tasks,scenes,records,outputs,version)
    except (KeyError,TypeError,IndexError,AttributeError,OverflowError) as exc:
        raise ValueError("missing or malformed review evidence") from exc
