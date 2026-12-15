"""Two clean public rebuilds. No originals, third-party crates, private clients or model runs."""
import argparse
from collections import Counter
from pathlib import Path, PurePosixPath
import subprocess
import sys
import tempfile
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from common import E,IDS,VERSION,compare,encoded,fingerprint,keyed,load,require,sha

A="execution/admission/"
R=A+"release/"
V=A+VERSION+"/"
OLD="execution/next/v1-candidate.2/"
PRODUCTS={V+name for name in ("tasks.csv","scenarios.csv","gates.csv","held.csv","excluded.csv",
                             "scored.csv","summary.json")}|{R+"changes.csv",R+"independent/receipt.json"}
DOC=load(HERE/"source.json")
SCRIPTS={R+"build.py",R+"independent/verify.py"}
INPUT=set(DOC["sha256"])|SCRIPTS|{R+"source.json","data/endpoints.csv",
      "execution/p5/lineage/assignments.csv","execution/p5/lineage/pairs.csv"}


def project(root):
    tasks=keyed(root/V/"tasks.csv",ids=IDS)
    old=keyed(root/OLD/"tasks.csv",ids=IDS)
    delta=keyed(root/R/"changes.csv",ids=IDS)
    pending=keyed(root/V/"held.csv",ids=IDS)
    summary=load(root/V/"summary.json")
    proof=load(root/R/"independent/receipt.json")
    ledger=load(root/R/"review-ledger.json")
    configured=load(root/A/"review/configurations.csv")
    plan=load(root/A/"scope/scenarios.csv")
    frames=load(root/A/"review/pilot-scope.json")
    scenes=keyed(root/V/"scenarios.csv","scenario_id")
    approved=keyed(ledger["records"])
    require(ledger["catalog_sha256"]==fingerprint([list(tasks.values()),list(scenes.values())]),
            "wrong evidence catalog")
    checks=sorted((r["a_id"],r["scenario_id"],r["configuration"]) for r in configured)
    require(len(checks)==len(set(checks))==23 and all(x["approved"]=="no" for x in configured)
            and checks==sorted((i,s,c) for i,r in frames.items()
                              for s,profiles in r["proposed_configurations"].items() for c in profiles)
            and {s for _,s,_ in checks}=={x["scenario_id"] for x in plan if x["proposed_required"]=="1"},
            "configuration requirements changed")
    scored={k:0 for k in ("runtime","compile")}
    for i,t in tasks.items():
        decision=approved.get(i,{}).get("decision","hold")
        if decision=="admit":scored[t["track"]]+=1
        require(t["decision"]==decision and pending[i]["status"]==t["status"] and
                delta[i]["previous_status"]==old[i]["status"] and delta[i]["status"]==t["status"] and
                delta[i]["isolation_group"]==t["isolation_group"] and
                int(delta[i]["new_scenarios"])==int(t["known_scenarios"])-int(old[i]["known_scenarios"]),
                "mismatched change record")
    require(summary["scored_by_track"]==proof["scored_by_track"]==scored and not any(scored.values())
            and not load(root/V/"scored.csv") and not load(root/V/"excluded.csv")
            and not any(x["scoring"]!="no" or x["task_id"] for x in scenes.values())
            and not summary["frozen"] and summary["official_denominator"] is summary["repair_rate"] is None,
            "ineligible freeze")
    require(Counter(r["status"] for r in tasks.values())==proof["counts"]["status"]==summary["status"]
            and sum(int(d["new_scenarios"]) for d in delta.values())==summary["new_scenarios"]==10
            and len(scenes)==summary["identified_scenarios"]==83,"summary drift")
    hashes={}
    for field,cols in {"identity":["case_id","track","source_sha256","reference_sha256"],
                       "groups":["split_group","isolation_group"],"decisions":["decision","review_digest","task_id"],
                       "status":["status"]}.items():
        def view(rows):return [[i]+[rows[i][k] for k in cols] for i in sorted(rows)]
        require(view(old)==view(tasks),"changed "+field)
        hashes[field]=fingerprint(view(tasks))
    hashes.update(proposed=fingerprint(checks),scenarios=fingerprint(scenes),scoring=fingerprint(scored),
                  signed=fingerprint(approved),holds=fingerprint(pending))
    return hashes


def once():
    require(not INPUT&PRODUCTS and len(PRODUCTS)==9,"inputs include outputs")
    hashes={}
    with tempfile.TemporaryDirectory(prefix="miragent-candidate3-") as tmp:
        root=Path(tmp).resolve()
        ev=root/"evaluation"
        require(not any(root.iterdir()),"nonempty directory")
        for name in sorted(INPUT):
            rel=PurePosixPath(name)
            path=E/rel
            require(not rel.is_absolute() and ".." not in rel.parts and path.resolve()==path
                    and not name.startswith(V) and name!=R+"rebuild-receipt.json","unapproved input path")
            b=path.read_bytes()
            dest=ev/rel
            dest.parent.mkdir(parents=True,exist_ok=True)
            with dest.open("xb") as f:f.write(b)
            hashes[name]=sha(b)
        require(all(not (ev/name).exists() for name in PRODUCTS),"copied output")
        for src in ("build.py","independent/verify.py"):
            subprocess.run([sys.executable,"-I","-B",str(ev/R/src),"--create"],check=True,
                           cwd=root,stdout=subprocess.DEVNULL)
        outputs={}
        for name in sorted(PRODUCTS):
            generated=ev/name
            original=E/name
            require(original.resolve()==original and generated.resolve()==generated
                    and original.read_bytes()==generated.read_bytes(),name+" differs")
            outputs[name]=sha(generated.read_bytes())
        require(all(sha((ev/n).read_bytes())==h for n,h in hashes.items()),"modified input")
        require({str(p.relative_to(ev)) for p in ev.rglob("*") if p.is_file()}==INPUT|PRODUCTS,"extra file")
        return hashes,outputs,project(ev)


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--create",action="store_true")
    args=p.parse_args()
    first=once()
    require(first==once() and first[2]==project(E),"inconsistent rebuilds")
    inputs,outputs,views=first
    proof=dict(version=VERSION,source=DOC["input_commit"],runs=2,match=True,
               input_sha256=inputs,result_sha256=outputs,comparisons_sha256=views,copied_results=0,
               script_sha256=sha(Path(__file__).read_bytes()),new_target_executions=0,
               scope="public inventory and evidence projections only")
    compare({HERE/"rebuild-receipt.json":encoded(proof)},args.create)
    print(len(inputs),"public inputs, 2 clean directories,",len(outputs),"byte-identical outputs.")


if __name__=="__main__":main()
