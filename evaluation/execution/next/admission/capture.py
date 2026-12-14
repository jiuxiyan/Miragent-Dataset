"""Capture a redacted ledger from the evaluator-owned case store. No client/target execution."""
from pathlib import Path
import argparse
import sys
from policy import (HERE,EXEC,VERSION,GATES,catalog,check,digest,identity,index_catalog,
                    json_bytes,keys,load,obj_hash,review_decisions)
import json

EVAL=EXEC.parent
sys.path.insert(0,str(EVAL))
import review


def read_private(folder, name):
    raw=review.private_file(folder,name).read_bytes()
    return json.loads(raw,object_pairs_hook=keys),digest(raw)


def capture(root,tasks,scenes,version=VERSION):
    check(root.is_dir() and not root.is_symlink() and EVAL.parent not in root.resolve().parents,
          "expected an external evaluator case directory")
    rows,by_case=index_catalog(tasks,scenes)
    source={x["a_id"]:x for x in review.rows("cases.jsonl")}
    result=[]
    unsigned=[]
    indexes=0
    for i in sorted(rows):
        folder=root/i
        check(folder.is_dir() and not folder.is_symlink() and (folder/"index.json").is_file(),i)
        indexes+=1
        decision=folder/"decision.json"
        check(not decision.is_symlink(),i)
        if not decision.exists():
            if (folder/"record.json").exists():
                unsigned.append(i)
            continue
        obj,raw_hash=read_private(folder,"decision.json")
        expected=identity(rows[i],by_case[i],version)
        check(all(obj.get(k)==v for k,v in expected.items()), i+" review identity")
        check(obj["signed_off"] is True and review.nonempty(obj["reviewer"]) and
              review.nonempty(obj["reason"]),i+" signoff")
        r=dict(expected,decision=obj["decision"],signed_off=True,reviewer_digest=obj_hash(obj["reviewer"]),
               reason_digest=obj_hash(obj["reason"]),record_digest=raw_hash,method_tuning=obj["method_tuning"])
        if obj["decision"] in {"admit","merge"}:
            evidence,h=read_private(folder,"record.json")
            check(obj["technical_record_sha256"]==h and evidence["review"]["reviewer"]==obj["reviewer"],
                  "technical and admission records disagree")
            review.validate(source[i],evidence,folder)
            r.update(technical_review_valid=True,technical_record_sha256=h,
                     group_cleared=obj["group_cleared"],task_id=obj["task_id"],members=obj["members"],
                     objective_digest=obj["objective_digest"],required=obj["required"],gates={},observations={})
            check(set(obj["gates"])==set(GATES) and set(obj["observations"])==set(obj["required"]),i)
            for g,ref in obj["gates"].items():
                gh=review.artifact(folder,ref)
                gate,_=read_private(folder,ref["file"])
                check(all(gate.get(k)==v for k,v in expected.items()) and gate["gate"]==g
                      and gate["reviewer"]==obj["reviewer"] and review.nonempty(gate["basis"]),i+" gate "+g)
                r["gates"][g]={"pass":gate["pass"],"sha256":gh}
                if g=="binding":
                    r["binding"]={k:gate[k] for k in ("tree","compiled_tree","patch","receipt_patch","dependency_graph")}
                if g=="scope":
                    check(gate["required"]==r["required"] and gate["objective_digest"]==r["objective_digest"]
                          and gate["members"]==r["members"],"scope mismatch")
            for sid,ref in obj["observations"].items():
                linked={}
                for side,archive in (("old","source_sha256"),("reference","reference_sha256")):
                    pointer=ref[side]
                    linked[side+"_receipt"]=review.artifact(folder,pointer)
                    obs,_=read_private(folder,pointer["file"])
                    check(obs["a_id"]==i and obs["case_id"]==rows[i]["case_id"] and obs["side"]==side
                          and obs["scenario_id"]==sid and obs["version"]==version
                          and obs["archive_sha256"]==expected[archive]
                          and obs["contract_verified"] is True and obs["infrastructure_failure"] is False,i+" receipt")
                    if side=="old":
                        linked.update({k:obs[k] for k in ("scenario_id","tree","patch","dependency_graph",
                                                          "contract_verified","environment")})
                    else:
                        linked["reference_environment"]=obs["environment"]
                r["observations"][sid]=linked
        result.append(r)
    review_decisions(tasks,scenes,result,version)
    return dict(version=version,source="private_review_store",indexed_cases=indexes,
                review_validator=digest((EVAL/"review.py").read_bytes()),unsigned=unsigned,
                records=result,catalog_sha256=obj_hash([tasks,scenes]))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--private",type=Path,default=EVAL.parent.parent/"Miragent-A120-private/cases")
    p.add_argument("--create",action="store_true")
    args=p.parse_args()
    record=capture(args.private,*catalog())
    out=HERE/"initial.json"
    if args.create:
        with out.open("xb") as f:f.write(json_bytes(record))
    check(out.read_bytes()==json_bytes(record),"admission changes require a new ledger")
    print(record["indexed_cases"],"indexes,",len(record["records"]),"review decisions,",len(record["unsigned"]),"unsigned")


if __name__=="__main__":
    main()
