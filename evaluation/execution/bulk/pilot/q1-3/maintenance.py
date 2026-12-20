"""Count distinct archived change references. Do not read, apply or release patch content."""
from collections import defaultdict
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from originals import IDS, STORE, compare, keyed, load, records, require, sha
from common import table


def build():
    original = keyed(load(HERE.parent / "originals.json")["cases"])
    indexes = {}
    ownership = defaultdict(set)
    for n in range(1,121):
        i = f"A-{n:03d}"
        idx = STORE / "cases" / i / "index.json"
        if i in IDS:
            require(sha(idx.read_bytes()) == original[i]["index_sha256"], "pilot index changed")
        indexes[i] = load(idx)["members"]
        for m in indexes[i]:
            ownership[m["sha256"]].add(i)
    report=[]
    for i in IDS:
        members=indexes[i]
        patches=[m["sha256"] for m in members if "reference_fix_patch" in m["roles"]]
        unique=set(patches)
        linked,upstream=set(),set()
        docs={m["sha256"] for m in members if m["member"].endswith(".json")}
        for h in docs:
            obj=STORE / "objects" / h[:2] / h
            require(obj.resolve()==obj and sha(obj.read_bytes())==h, "report changed")
            for rec in records(json.loads(obj.read_bytes())):
                linked.update(x for x in rec.values() if isinstance(x,str) and x in unique)
                for field in ("upstream_patch_sha256","patch_sha256"):
                    val=rec.get(field)
                    if isinstance(val,str) and val in unique and (
                            field=="upstream_patch_sha256" or rec.get("upstream_patch")):
                        upstream.add(val)
        report.append(dict(a_id=i,tagged_references=len(patches),distinct_changes=len(unique),
                           shared_across_ids=sum(len(ownership[h])>1 for h in unique),
                           distinct_json=len(docs),matched_digest_values=len(linked),
                           explicit_upstream_links=len(upstream),reviewed_binding="unconfirmed"))
    return table(report)


if __name__=="__main__":
    compare({HERE/"maintenance.csv":build()})
    print("Archived change provenance recounted. No task-level approval inferred.")
