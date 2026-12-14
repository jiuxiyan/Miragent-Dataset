"""Recreate seven candidate outputs and the independent receipt twice, without copying any of them."""
from pathlib import Path
import argparse
from hashlib import sha256
import json
import subprocess
import sys
import tempfile

P = Path(__file__).resolve().parent
E = P.parents[1]
VERSION = "v1-candidate.1"
HERE = "execution/p5/"
INPUTS = """
data/cases.jsonl data/endpoints.csv data/readiness.csv data/recovered/cases.csv
data/recovered/scored.csv data/recovered/summary.json review.py
adjudication/controls.csv adjudication/review.jsonl results/macos-arm64/reference-controls.jsonl
execution/cases.csv execution/p1/public.json execution/p2/decisions.json execution/p2/binding.json
execution/p2/history/history.json execution/p2/regression/summary.json
execution/p3/bindings/compile.csv execution/p3/bindings/runtime.csv execution/p3/controls/receipts.jsonl
execution/p4/controls/held.json execution/p4/controls/receipts.json execution/p4/dispositions.csv
execution/p4/groups.csv execution/p4/materials/cases.csv execution/p4/projects/cases.csv execution/p4/scope/cases.csv
""".split()
INPUTS += [HERE+s for s in """
build.py review-scan.json lineage/assignments.csv controls/cases.csv visibility/cases.csv
pilot/review.json pilot/repeat.json compile/cases.csv compile/scenarios.csv independent/verify.py
""".split()]
RESULTS = [VERSION+"/"+n for n in "tasks.csv scenarios.csv scored.csv held.csv excluded.csv gates.csv summary.json".split()]
RESULTS += ["independent/receipt.json"]


def require(cond, msg):
    if not cond:
        raise ValueError(msg)


def digest(raw):
    return sha256(raw).hexdigest()


def once():
    with tempfile.TemporaryDirectory(prefix="miragent-candidate-") as tmp:
        root=Path(tmp).resolve()
        ev=root/"evaluation"
        dest=ev/"execution/p5"
        inputs={}
        for rel in sorted(INPUTS):
            src=E/rel
            require(src.resolve()==src,"indirect input "+rel)
            raw=src.read_bytes()
            target=ev/rel
            target.parent.mkdir(parents=True,exist_ok=True)
            with target.open("xb") as f:f.write(raw)
            inputs[rel]=digest(raw)
        require(not (dest/VERSION).exists() and not (dest/"independent/receipt.json").exists(),"dirty")
        for tool,arg in [("build.py","--create"), ("independent/verify.py","--write")]:
            subprocess.run([sys.executable,"-I","-B",str(dest/tool),arg],
                           cwd=root,check=True,stdout=subprocess.DEVNULL)
        hashes={}
        for rel in RESULTS:
            b=(dest/rel).read_bytes()
            require((P/rel).read_bytes()==b and (P/rel).resolve()==P/rel,"output drift "+rel)
            hashes[rel]=digest(b)
        require({x.name for x in (dest/VERSION).iterdir()}=={Path(r).name for r in RESULTS[:-1]},"extra files")
        return inputs,hashes


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--create",action="store_true",help="write once to a fresh receipt path")
    args=p.parse_args()
    first=once()
    second=once()
    require(first==second,"clean rebuild mismatch")
    receipt=dict(version=VERSION,parent="de4d6e401e5b289c07b895738d1ad5b1ac42512e",runs=2,
                 scope="candidate_tables_from_published_evidence",candidate_outputs_copied=0,
                 program_sha256=digest(Path(__file__).read_bytes()),inputs_sha256=first[0],
                 outputs_sha256=first[1],equal_to_each_other=True,equal_to_saved=True,
                 reevaluated_targets=0,admission_granted=False)
    raw=(json.dumps(receipt,indent=2,sort_keys=True)+"\n").encode()
    output=P/"rebuild-receipt.json"
    if args.create:
        with output.open("xb") as f:f.write(raw)
    require(output.read_bytes()==raw,"stored rebuild evidence changed")
    print("Two clean reconstructions matched all seven outputs and the independent receipt.")


if __name__=="__main__":
    main()
