"""Cross-check generated partitions and ownership without importing the generator."""
from collections import Counter,defaultdict
from hashlib import sha256
import json


def require(ok):
    if not ok:
        raise ValueError("independent review mismatch")


def signature(x):
    return sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def verify(source,scenarios,records,tasks,scenes,scored,version):
    original={r["a_id"]:r for r in source}
    vote={r["a_id"]:r for r in records}
    scores={r["task_id"]:r for r in scored}
    require(len(source)==len(original)==len(tasks) and len(records)==len(vote)
            and len(scores)==len(scored) and set(vote)<=original.keys())
    scenes_by_id=defaultdict(dict)
    for row in scenarios:
        require(row["a_id"] in original and row["scenario_id"].startswith(row["a_id"]+"-"))
        scenes_by_id[row["a_id"]][row["scenario_id"]]=row
    require(len(scenarios)==len(scenes)==len(set(s["scenario_id"] for s in scenarios)))
    require(len({t["case_id"] for t in tasks})==len(tasks))
    require({r["a_id"] for r in tasks}==original.keys())
    required={}
    members=defaultdict(set)
    locked={r["isolation_group"] for r in records if r["method_tuning"]=="used" or r["decision"]=="development"}
    for row in tasks:
        i=row["a_id"]
        base=original[i]
        r=vote.get(i)
        require(all(row[k]==v for k,v in base.items() if k!="decision"))
        require(row["decision"]==(r["decision"] if r else "hold"))
        require(row["review_digest"]==(r["record_digest"] if r else ""))
        if r:
            require(all(r[k]==base[k] for k in ("case_id","track","source_sha256","reference_sha256","isolation_group")))
            require(r["signed_off"] is True and r["version"]==version and
                    r["catalog_sha256"]==signature(scenes_by_id[i]))
        if row["decision"] not in ("admit","merge"):
            require(row["decision"] in {"hold","exclude","development"} and not row["task_id"])
            continue
        group=base["isolation_group"]
        root=r["task_id"]
        require(row["task_id"]==root and (root==i)==(row["decision"]=="admit") and root in scores)
        require(group not in locked and group==scores[root]["isolation_group"] and
                row["track"]==scores[root]["track"] and r["method_tuning"]=="unused" and r["group_cleared"] is True)
        require(r["objective_digest"]==scores[root]["objective_digest"] and r["technical_review_valid"] is True)
        require(set(r["gates"])=={"scope","visibility","behavior","comparability","review","binding"}
                and all(g["pass"] is True and len(g["sha256"])==64 for g in r["gates"].values()))
        b=r["binding"]
        require(b["tree"]==b["compiled_tree"] and b["patch"]==b["receipt_patch"])
        need=set(r["required"])
        require(len(need)==len(r["required"]) and need==set(r["observations"]) and need<=scenes_by_id[i].keys())
        target="target" if base["track"]=="runtime" else "compile_target"
        require({target,"legal_control","private_regression"}<={scenes_by_id[i][x]["role"] for x in need})
        require(all(s in need for s,x in scenes_by_id[i].items() if x["role"]==target))
        for s in need:
            obs=r["observations"][s]
            require(obs["contract_verified"] is True and obs["scenario_id"]==s and obs["environment"]==obs["reference_environment"]
                    and all(obs[k]==b[k] for k in ("tree","patch","dependency_graph")))
            required[s]=root
        members[root].add(i)
    require(set(scores)==set(members) and len({s["objective_digest"] for s in scored})==len(scored))
    for k,s in scores.items():
        require(k in members[k] and s["members"].split()==sorted(members[k]))
        require(all(vote[i]["members"]==sorted(members[k]) for i in members[k]))
        require(s["required"].split()==sorted(x for x,root in required.items() if root==k))
    expected={s["scenario_id"]:s for s in scenarios}
    require(set(expected)=={s["scenario_id"] for s in scenes})
    for s in scenes:
        sid=s["scenario_id"]
        require(all(s[k]==v for k,v in expected[sid].items() if k!="scoring"))
        require(s["task_id"]==required.get(sid,"") and s["scoring"]==("yes" if sid in required else "no"))
    return dict(rows=len(tasks),decisions=dict(Counter(t["decision"] for t in tasks)),
                approved_objectives=len(scores),scoring_scenarios=len(required))
