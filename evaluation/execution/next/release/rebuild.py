"""Two isolated rebuilds from a fixed input list. No benchmark targets, client sources or private store."""
from collections import Counter
from pathlib import Path
from hashlib import sha256
import subprocess
import tempfile
import csv
import sys
import json
import argparse

HERE=Path(__file__).resolve().parent
E=HERE.parents[2]
V="v1-candidate.2"
N="execution/next/"
INPUTS="""review.py data/cases.jsonl data/endpoints.csv data/recovered/cases.csv
execution/p5/lineage/assignments.csv execution/p5/lineage/pairs.csv
execution/p5/v1-candidate.1/tasks.csv execution/p5/v1-candidate.1/scenarios.csv""".split()
INPUTS += [N+f for f in """
admission/initial.json admission/policy.py admission/verify.py
pilots/index.csv pilots/compile/new_scenarios.csv pilots/compile/cases.csv pilots/compile/receipts.json
pilots/runtime/cases.csv pilots/runtime/receipts.json
priority/index.csv priority/normal/cases.csv priority/normal/new_scenarios.csv priority/normal/receipts.json
priority/compat/cases.csv priority/compat/new_scenarios.csv priority/compat/receipts.json
priority/compile/cases.csv remaining/coverage/cases.csv remaining/coverage/new_scenarios.csv
remaining/coverage/receipts.json remaining/dependencies/views.csv remaining/groups/usage.csv
remaining/groups/cases.csv remaining/recovery/cases.csv remaining/cases.csv remaining/visibility.csv
remaining/summary.json release/build_release.py release/source.json release/review-ledger.json
release/independent/verify.py
""".split()]
OUTPUTS=[N+V+"/"+n for n in ("tasks.csv","scenarios.csv","gates.csv","held.csv","scored.csv","excluded.csv","summary.json")]
OUTPUTS += [N+"release/changes.csv",N+"release/independent/receipt.json"]


def sha(b):
    return sha256(b).hexdigest()


def need(cond,what):
    if not cond:raise ValueError(what)


def snapshot(d):
    def table(path):
        with (d/path).open(newline="",encoding="utf-8-sig") as f:return list(csv.DictReader(f))
    rows=table(N+V+"/tasks.csv")
    stats=json.loads((d/N/V/"summary.json").read_bytes())
    proof=json.loads((d/N/"release/independent/receipt.json").read_bytes())
    delta=table(N+"release/changes.csv")
    old=table("execution/p5/v1-candidate.1/tasks.csv")
    need(len(rows)==stats["cases"]==len(delta)==len(old)==120,"count")
    need(Counter(r["status"] for r in rows)==stats["status"],"summary")
    need(stats["reviewed_by_track"]==proof["by_track"] and stats["isolation_groups"]==proof["groups"],"review")
    need(stats["identified_scenarios"]==proof["logical_scenarios"]["total"] and
         stats["with_legal_pair"]["cases"]==proof["any_matched_public_pair"]["cases"],"coverage")
    need(not stats["frozen"] and stats["official_denominator"] is None and
         stats["repair_rate"] is None and stats["formal_review_records"]==proof["signed_approvals"]==0,
         "unreviewed freeze")
    def project(data,fields):
        return sorted([[r[k] for k in fields] for r in data])
    def pin(data,fields):
        return sha(json.dumps(project(data,fields),ensure_ascii=False).encode())
    identity=("a_id","case_id","track","source_sha256","reference_sha256")
    groups=("a_id","split_group","isolation_group")
    decisions=("a_id","decision")
    for fields in (identity,groups,decisions):
        need(project(rows,fields)==project(old,fields),"unexpected change "+repr(fields))
    need(sum(int(x["new_scenarios"]) for x in delta)==stats["new_scenarios"],"delta")
    need({x["a_id"]:[x["previous_status"],x["status"]] for x in delta
          if x["previous_status"]!=x["status"]}==stats["changed_status"],"status diff")
    return dict(identity=pin(rows,identity),groups=pin(rows,groups),decisions=pin(rows,decisions),
                current_status=pin(rows,("a_id","status")),scenario_counts=pin(rows,("a_id","known_scenarios")))


def once():
    raw_inputs={}
    with tempfile.TemporaryDirectory(prefix="miragent-rebuild-") as s:
        root=Path(s).resolve()
        ev=root/"evaluation"
        need(not any(root.iterdir()) and set(INPUTS).isdisjoint(OUTPUTS),"unclean")
        for name in INPUTS:
            f=E/name
            need(f.resolve()==f,"indirect source")
            b=f.read_bytes()
            dest=ev/name
            dest.parent.mkdir(parents=True,exist_ok=True)
            with dest.open("xb") as handle:handle.write(b)
            raw_inputs[name]=sha(b)
        need(all(not (ev/f).exists() for f in OUTPUTS),"stale file")
        for entry in ("build_release.py","independent/verify.py"):
            subprocess.run([sys.executable,"-I","-B",str(ev/N/"release"/entry),"--create"],
                           cwd=root,check=True,stdout=subprocess.DEVNULL)
        hashes={}
        for f in OUTPUTS:
            local=E/f
            need(local.resolve()==local and local.read_bytes()==(ev/f).read_bytes(),f+" not byte-identical")
            hashes[f]=sha(local.read_bytes())
        need({str(p.relative_to(ev)) for p in ev.rglob("*") if p.is_file()}==set(INPUTS+OUTPUTS),"extra file")
        return raw_inputs,hashes,snapshot(ev)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--create",action="store_true")
    args=parser.parse_args()
    result=once()
    need(result==once() and result[2]==snapshot(E),"mismatch")
    inputs,outputs,projections=result
    proof=dict(version=V,runs=2,source=json.loads((HERE/"source.json").read_bytes())["input_commit"],
               scope="redacted evidence, candidate projections, change table and independent checker",
               input_sha256=inputs,result_sha256=outputs,comparisons_sha256=projections,
               script_sha256=sha(Path(__file__).read_bytes()),copied_results=0,match=True,new_target_executions=0)
    output=HERE/"rebuild-receipt.json"
    content=(json.dumps(proof,sort_keys=True,indent=2)+"\n").encode()
    if args.create:
        with output.open("xb") as f:f.write(content)
    need(content==output.read_bytes(),"drift in rebuild receipt")
    print(len(inputs),"inputs; two empty-directory rebuilds match",len(outputs),"published outputs.")


if __name__=="__main__":
    main()
