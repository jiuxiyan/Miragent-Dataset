"""Validate per-case evidence privately. No test execution or automatic approval."""
import argparse
import json
import re
from pathlib import Path
from stage import require, rows, sha

def blank(c):
    return {
        "case_id":c["case_id"],"source_sha256":c["source_sha256"],"track":c["track"],
        "environment":{"toolchain":None,"target":None,"profile":None,
                       "features":None,"flags":None,"seeds":None,"repetitions":None},
        "goal":None,"editable_paths":[],"api_policy":None,
        "provenance":None,"witness":None,"original_report":None,"visible_diagnostic":None,
        "baseline":{"observed":None,"target_confirmed":False,"bound_source_sha256":None},
        "reference":{"endpoint":c["reference_endpoint"],"observed":None,"receipt":None},
        "allowed_outcomes":[],"rejection_rule":None,
        "legal_controls":[],"hidden_regressions":[],
        "review":{"approved":False,"inputs_redacted":False,"reviewer":None}
    }


def nonempty(s):
    return isinstance(s,str) and bool(s.strip())


def artifact(root, obj):
    require(isinstance(obj,dict) and nonempty(obj.get("file")), "missing evidence file")
    name=Path(obj["file"])
    require(not name.is_absolute() and ".." not in name.parts, "invalid evidence path")
    path=(root/name).resolve()
    require(root.resolve() in path.parents and path.is_file() and path.stat().st_size>0, "missing artifact")
    require(sha(path.read_bytes())==obj.get("sha256"),"evidence digest mismatch")
    return obj["sha256"]


def validate(c, record, root):
    for key in ("case_id","track","source_sha256"):
        require(record[key]==c[key],"identity mismatch")
    require(record["provenance"] in {"original","independent_reviewed"},"unverified provenance")
    require(nonempty(record["goal"]),"missing goal")
    paths=record["editable_paths"]
    require(isinstance(paths,list) and paths and all(nonempty(p) and not Path(p).is_absolute()
        and ".." not in Path(p).parts and Path(p).parts[:1]==("src",) for p in paths),
        "limit edits to reviewed subject src paths")
    require(record["api_policy"] in {"preserve","reviewed_change"},"unknown API policy")
    env=record["environment"]
    require(all(nonempty(env[k]) for k in ["toolchain","profile","target"]), "incomplete environment")
    require(all(isinstance(env[k],list) and all(isinstance(x,str) for x in env[k])
                for k in ["features","flags","seeds"]), "explicit environment arrays required")
    require(type(env["repetitions"]) is int and env["repetitions"]>0,"missing repetition count")
    witness=artifact(root,record["witness"])
    original=artifact(root,record["original_report"])
    public=artifact(root,record["visible_diagnostic"])
    baseline=record["baseline"]
    require(baseline["bound_source_sha256"]==c["source_sha256"] and baseline["target_confirmed"] is True,
            "unconfirmed source or target")
    expected="compile_accepted" if c["track"]=="compile" else "target_ub"
    require(baseline["observed"]==expected,"wrong baseline phase")
    reference=record["reference"]
    require(reference["endpoint"]==c["reference_endpoint"],"incorrect reference endpoint")
    ref=artifact(root,reference["receipt"])
    require(ref not in {witness,original,public},"reference not independent")
    allowed=record["allowed_outcomes"]
    valid={"expected_compile_rejection"}
    if c["track"]=="runtime":
        valid.update({"normal","specified_panic","specified_abort","handled_panic"})
    require(isinstance(allowed,list) and allowed and set(allowed)<=valid,"invalid oracle")
    require(reference["observed"] in allowed,"uncalibrated oracle")
    if "expected_compile_rejection" in allowed:
        require(nonempty(record["rejection_rule"]),"missing rejection diagnostic rule")
    visible=(root/record["visible_diagnostic"]["file"]).read_text(encoding="utf8")
    require(not any(x and x in visible for x in [c["case_id"], c["a_id"], *c["fix_commits"]])
            and not re.search(r"(?i)root_cause|reference_endpoint|fix_commit|/Users/|/home/|RUSTSEC-\d",visible),
            "review diagnostic for leakage")
    used={ref,public,original,witness}
    for key in ("legal_controls","hidden_regressions"):
        tests=record[key]
        require(isinstance(tests,list) and tests,"missing "+key)
        for test in tests:
            require(nonempty(test["assertion"]) and test["passed"] is True,"unvalidated check")
            digest=artifact(root,test["receipt"])
            require(digest not in used,"repeated receipt")
            used.add(digest)
    review=record["review"]
    require(nonempty(review["reviewer"]) and review["approved"] is True
            and review["inputs_redacted"] is True,"review incomplete")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=("init","check"))
    parser.add_argument("directory",type=Path,help="private evidence directory outside repository")
    args=parser.parse_args()
    root=args.directory.resolve()
    repo=Path(__file__).resolve().parents[1]
    require(root!=repo and repo not in root.parents,"keep private records outside this repository")
    cases=rows("cases.jsonl")
    if args.mode=="init":
        root.mkdir(parents=True,exist_ok=False)
        for c in cases:
            folder=root/c["a_id"]
            folder.mkdir()
            (folder/"record.json").write_text(json.dumps(blank(c),indent=2,ensure_ascii=False)+"\n",encoding="utf8")
        return
    require(root.is_dir(),"missing evidence directory")
    passed=[]
    rejected={}
    for c in cases:
        folder=root/c["a_id"]
        try:
            require(folder.resolve().parent==root,"unexpected case folder")
            record=json.loads((folder/"record.json").read_text(encoding="utf8"))
            validate(c,record,folder)
            passed.append({"case_id":c["case_id"],"track":c["track"],"split_group":c["split_group"]})
        except (OSError,ValueError,TypeError,KeyError,AttributeError) as exc:
            rejected[c["a_id"]]=str(exc)
    print(json.dumps({"reviewed_candidates":passed,"held":rejected},indent=2,ensure_ascii=False))


if __name__=="__main__":
    main()
