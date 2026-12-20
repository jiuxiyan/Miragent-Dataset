"""Validate private case evidence. No execution, automatic approval or scoring.

Use relative POSIX file names. editable_paths lists individual subject files.
For each allowed panic/abort outcome, supply outcome_rules[outcome] describing
the expected observable behavior. Reviewers still check the receipt contents.
"""
import argparse
import json
import re
from pathlib import Path, PureWindowsPath
from stage import require, rows, sha, sums, verified


def blank(c):
    return {
        "case_id":c["case_id"],"source_sha256":c["source_sha256"],"track":c["track"],
        "environment":{"toolchain":None,"target":None,"profile":None,
                       "features":None,"flags":None,"seeds":None,"repetitions":None},
        "goal":None,"editable_paths":[],"api_policy":None,
        "provenance":None,"witness":None,"original_report":None,"visible_diagnostic":None,
        "baseline":{"observed":None,"target_confirmed":False,"bound_source_sha256":None},
        "reference":{"endpoint":c["reference_endpoint"],"observed":None,"receipt":None},
        "allowed_outcomes":[],"rejection_rule":None,"outcome_rules":{},
        "legal_controls":[],"hidden_regressions":[],
        "review":{"approved":False,"inputs_redacted":False,"reviewer":None}
    }


def nonempty(s):
    return isinstance(s,str) and bool(s.strip())


def relative_file(name):
    require(nonempty(name) and not PureWindowsPath(name).drive and "\\" not in name
            and not any(x in ("", ".", "..") for x in name.split("/"))
            and not any(ord(ch)<32 for ch in name), "invalid relative file path")
    return Path(name)


def private_file(root, name):
    path=root
    require(root.is_dir() and not root.is_symlink(), "invalid case folder")
    for part in relative_file(name).parts:
        path=path/part
        require(not path.is_symlink(), "symlink in evidence path")
    require(path.is_file() and root.resolve() in path.resolve().parents, "missing artifact")
    return path


def artifact(root, obj, *, visible=False):
    require(isinstance(obj,dict), "missing evidence file")
    raw=private_file(root,obj.get("file")).read_bytes()
    require(raw.strip() and not raw.startswith(b"version https://git-lfs.github.com/spec/v1"),
            "empty evidence or Git LFS pointer")
    digest=sha(raw)
    require(digest==obj.get("sha256"),"evidence digest mismatch")
    if visible:
        text=raw.decode("utf-8-sig")
        require(nonempty(text) and "\x00" not in text, "invalid diagnostic text")
        return digest,text
    return digest


# Screen the text that could reach the repair model. This complements manual review.
LEAK=re.compile(
    r"(?i)MRG-CRATES-|\b[ABC]-\d{3}\b|\bB(?:\d{8}-)?\d{3}\b|"
    r"root[ _-]?cause|reference[ _-]?endpoint|fix[ _-]?commit|fixed[ _-]?version|"
    r"hidden_regressions|/Users/|/home/|/tmp/|[A-Z]:[\\/]Users[\\/]|"
    r"RUSTSEC-\d|CVE-\d{4}-\d+|GHSA-|github\.com/[^\s]+/(?:commit|pull)/"
)
EXIT_ONLY=re.compile(
    r"(?i)\s*(?:(?:process\s+)?(?:exit(?:[ _-]?(?:code|status))?|return[ _-]?code|"
    r"status|退出码|返回码)\s*(?:==?|:|为|is|equals)?\s*)?-?\d+\s*[.。]?\s*"
)


def check_visibility(c,text):
    forbidden=[c["case_id"],c["a_id"],c["family"],c["snapshot_batch"],
               *(commit[:7] for commit in c["fix_commits"])]
    require(not LEAK.search(text) and not any(x and x.lower() in text.lower() for x in forbidden),
            "review visible inputs for leakage")


def check_oracle(c,record):
    allowed=record["allowed_outcomes"]
    rejection="expected_compile_rejection"
    exceptional={"specified_panic","specified_abort","handled_panic"}
    valid={rejection}
    if c["track"]=="runtime":
        valid.update({"normal"}|exceptional)
    require(isinstance(allowed,list) and allowed and set(allowed)<=valid,"invalid oracle")
    require(record["reference"]["observed"] in allowed,"uncalibrated oracle")
    if rejection in allowed:
        rule=record["rejection_rule"]
        require(nonempty(rule) and not EXIT_ONLY.fullmatch(rule),"missing rejection diagnostic rule")
    for outcome in exceptional.intersection(allowed):
        rule=record.get("outcome_rules",{}).get(outcome)
        require(nonempty(rule) and not EXIT_ONLY.fullmatch(rule),"missing behavior rule for "+outcome)


def validate(c, record, root, index=None):
    for key in ("case_id","track","source_sha256"):
        require(record[key]==c[key],"identity mismatch")
    require(c["track"] in ("runtime","compile"),"unknown track")
    require(record["provenance"] in {"original","independent_reviewed"},"unverified provenance")
    require(nonempty(record["goal"]),"missing goal")
    paths=record["editable_paths"]
    require(isinstance(paths,list) and paths, "missing editable paths")
    if index is None:
        index=sums()
    for name in paths:
        path=relative_file(name)
        require(path.parts[0]=="src", "limit edits to reviewed subject src paths")
        member=c["source_tree"]+"/"+name
        require(member in index,"editable file absent from case inventory")
        verified(member,index)
    require(record["api_policy"] in {"preserve","reviewed_change"},"unknown API policy")
    env=record["environment"]
    require(all(nonempty(env[k]) for k in ["toolchain","profile","target"]), "incomplete environment")
    require(all(isinstance(env[k],list) and all(nonempty(x) for x in env[k])
                for k in ["features","flags","seeds"]), "explicit environment arrays required")
    require(type(env["repetitions"]) is int and env["repetitions"]>0,"missing repetition count")
    witness=artifact(root,record["witness"])
    original=artifact(root,record["original_report"])
    public,visible=artifact(root,record["visible_diagnostic"],visible=True)
    check_visibility(c,"\n".join([record["goal"],*paths,visible]))
    baseline=record["baseline"]
    require(baseline["bound_source_sha256"]==c["source_sha256"] and baseline["target_confirmed"] is True,
            "unconfirmed source or target")
    expected="compile_accepted" if c["track"]=="compile" else "target_ub"
    require(baseline["observed"]==expected,"wrong baseline phase")
    reference=record["reference"]
    require(reference["endpoint"]==c["reference_endpoint"],"incorrect reference endpoint")
    ref=artifact(root,reference["receipt"])
    used={ref,public,original,witness}
    require(len(used)==4,"reused witness, diagnostic or reference evidence")
    check_oracle(c,record)
    for key in ("legal_controls","hidden_regressions"):
        tests=record[key]
        require(isinstance(tests,list) and tests,"missing "+key)
        for test in tests:
            assertion=test["assertion"]
            require(nonempty(assertion) and test["passed"] is True,"unvalidated check")
            require(not EXIT_ONLY.fullmatch(assertion),"exit status alone is not a behavioral assertion")
            digest=artifact(root,test["receipt"])
            require(digest not in used,"repeated receipt")
            used.add(digest)
    review=record["review"]
    require(nonempty(review["reviewer"]) and review["approved"] is True
            and review["inputs_redacted"] is True,"review incomplete")


def unique_fields(items):
    obj=dict(items)
    require(len(obj)==len(items),"duplicate review field")
    return obj


def check(cases,root):
    require(root.is_dir(),"missing evidence directory")
    passed=[]
    rejected={}
    index=sums()
    for c in cases:
        folder=root/c["a_id"]
        try:
            path=private_file(folder,"record.json")
            record=json.loads(path.read_text(encoding="utf8"),object_pairs_hook=unique_fields)
            validate(c,record,folder,index)
            passed.append({"case_id":c["case_id"],"track":c["track"],"split_group":c["split_group"]})
        except (OSError,ValueError,TypeError,KeyError,AttributeError) as exc:
            rejected[c["a_id"]]=str(exc)
    return {"reviewed_candidates":passed,"held":rejected}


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
        root.mkdir(mode=0o700,parents=True,exist_ok=False)
        for c in cases:
            folder=root/c["a_id"]
            folder.mkdir()
            (folder/"record.json").write_text(json.dumps(blank(c),indent=2,ensure_ascii=False)+"\n",encoding="utf8")
        return
    print(json.dumps(check(cases,root),indent=2,ensure_ascii=False))


if __name__=="__main__":
    main()
