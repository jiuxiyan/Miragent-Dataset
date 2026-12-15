"""Public, non-executing data access for the admission review series."""
import csv
import hashlib
import io
import json
from pathlib import Path

BASE=Path(__file__).resolve().parent
EX=BASE.parent
E=EX.parent
OLD=EX/"next/v1-candidate.2"
VERSION="v1-candidate.3"
PILOTS=("A-119","A-062","A-075","A-074")
IDS={f"A-{n:03d}" for n in range(1,121)}
SIX=("g1_scope","g2_visibility","g3_pair","g4_behavior","g5_binding","g6_approval")


def require(ok, note):
    if not ok:
        raise ValueError(note)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def canonical(x):
    return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode()


def fingerprint(x):
    return sha(canonical(x))


def encoded(x):
    return (json.dumps(x,sort_keys=True,ensure_ascii=False,indent=2,allow_nan=False)+"\n").encode()


def table(rows,fields=None):
    s=io.StringIO(newline="")
    w=csv.DictWriter(s,fieldnames=fields or list(rows[0]),lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return s.getvalue().encode("utf-8-sig")


def unique_json(pairs):
    m=dict(pairs)
    require(len(m)==len(pairs),"duplicate key")
    return m


def load(p):
    if p.suffix==".csv":
        with p.open(encoding="utf-8-sig",newline="") as f:
            r=csv.DictReader(f,strict=True)
            require(r.fieldnames and len(r.fieldnames)==len(set(r.fieldnames)),p.name)
            rows=list(r)
            require(all(None not in x and None not in x.values() for x in rows),p.name)
            return rows
    return json.loads(p.read_bytes(),object_pairs_hook=unique_json)


def keyed(rows,key="a_id",ids=None):
    if isinstance(rows,Path):rows=load(rows)
    d={x[key]:x for x in rows}
    require(len(d)==len(rows) and all(d),"missing or duplicate "+key)
    if ids is not None:require(set(d)==set(ids),"unexpected "+key+" set")
    return d


def compare(files,create=False):
    if create:
        require(all(not k.exists() and not k.is_symlink() for k in files),"refusing to replace an existing snapshot")
        for k,b in files.items():
            k.parent.mkdir(parents=True,exist_ok=True)
            with k.open("xb") as f:f.write(b)
    for k,b in files.items():
        require(k.resolve()==k and k.read_bytes()==b,k.name+" differs")
