"""Compare the P5 evaluator-only repeat to P2 without exporting client contents."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

P = Path(__file__).resolve().parent
EX = P.parents[1]


def sha(b):
    return sha256(b).hexdigest()


def require(ok):
    if not ok:
        raise ValueError("unexpected calibration or legal regression receipt")


def normalized(line):
    item=json.loads(line)
    phases=item["phases"]
    require([x["stage"] for x in phases]==["metadata","check","miri"] and item["matched"] is True)
    wd=Path(json.loads(phases[0]["stdout"])["workspace_root"]).parent
    require(wd.is_absolute() and len(wd.parts)>3)
    for step in phases:
        require(step["returncode"]==0 and step.pop("elapsed_ms")>=0)
        for k in ("stderr","stdout"):
            step[k]=step[k].replace(str(wd),"$RUN")
    return item


def compare(folder,rerun,calibration):
    baseline=(EX/"p2/binding.json").read_bytes()
    require(calibration.read_bytes()==baseline)
    markers=json.loads(baseline)
    require(len(markers["observations"])==6 and len(markers["rejection_checks"])==11)
    previous=(folder/"original.jsonl").read_bytes().splitlines()
    repeat=rerun.read_bytes().splitlines()
    pins={x["receipt_sha256"] for x in json.loads((EX/"p2/regression/summary.json").read_bytes())["rows"]}
    require(len(previous)==len(repeat)==len(pins)==4 and pins==set(map(sha,previous)))
    rows=[]
    for a,b in zip(previous,repeat):
        x=normalized(a)
        require(x==normalized(b) and a!=b)
        rows.append(dict(a_id=x["a_id"],side=x["side"],previous_sha256=sha(a),
                         rerun_sha256=sha(b),matched=True,phases=3))
    require({(r["a_id"],r["side"]) for r in rows}==
            {(i,s) for i in ["A-062","A-074"] for s in ["old","reference"]})
    return dict(kind="P5_independent_repeat", normalized_fields=["workspace_parent","elapsed_ms"],
                normal_regression=rows,calibration_sha256=sha(baseline),calibration_byte_identical=True,
                marker_observations=6,negative_receipt_checks=11,target_runs=0,formal_approval=False)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private",type=Path,default=EX.parents[2]/"Miragent-A120-private/independent-p2")
    parser.add_argument("--fresh",type=Path)
    parser.add_argument("--calibration",type=Path,required=True)
    parser.add_argument("--create",action="store_true")
    args=parser.parse_args()
    out=P/"repeat.json"
    result=compare(args.private,args.fresh or args.private/"p5-recheck-1.jsonl",args.calibration)
    raw=(json.dumps(result,indent=2,sort_keys=True)+"\n").encode()
    if args.create:
        with out.open('xb') as f:f.write(raw)
    require(out.read_bytes()==raw)
    print("4 normalized repeat receipts and byte-identical calibration verified")
