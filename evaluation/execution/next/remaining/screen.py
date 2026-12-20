"""Apply P5 source visibility checks to the full inventory, no extracts or model inputs."""
from pathlib import Path
import sys
from collections import Counter
import argparse
from importlib.util import module_from_spec,spec_from_file_location
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'admission'))
from policy import EXEC,PREV,check,csv_bytes,load,obj_hash,unique
import json


def run():
    spec=spec_from_file_location("p5screen",EXEC/'p5/visibility/audit.py')
    src=module_from_spec(spec)
    spec.loader.exec_module(src)
    # P5 targeted 17 packages. Other packages include partial URL literals.
    # Record malformed fragments without retaining text or following links.
    classify=src.url_kind
    unresolved=[]
    def guarded(value):
        try:
            return classify(value)
        except ValueError:
            unresolved.append(1)
            return "other_links"
    src.url_kind=guarded
    baseline=unique(load(EXEC/'p5/visibility/cases.csv'))
    screens=unique(load(EXEC/'p4/input-audit.csv'))
    tasks=unique(load(PREV/'tasks.csv'))
    meta={
        c['a_id']:c for c in map(json.loads,(EXEC.parent/'data/cases.jsonl').read_text().splitlines())}
    rows=[]
    for i,c in sorted(meta.items()):
        unresolved.clear()
        s=screens[i]
        inventory=src.old_files(c,s)
        findings=[src.screen_file(c,j,n,b) for j,(n,b) in enumerate(inventory,1)]
        v=src.case_result(c,s,findings)
        check(v['release']=='held_for_review' and tasks[i]['source_sha256']==c['source_sha256'],i)
        if i in baseline:check({k:str(b) for k,b in v.items()}==baseline[i],i+' different triage')
        cols=('a_id','priority','files','hint_files','inclusion_files','inline_files','unscoped_test_attrs',
              'source_list_sha256','release')
        rows.append(dict(**{k:v[k] for k in cols},stage="rechecked" if i in baseline else "extended",
                  per_file_results_sha256=obj_hash(findings),unparsed_urls=len(unresolved),
                  next_step=("人工核对未解析的链接片段。 " if unresolved else "")+v["next_step"]))
    check(len(rows)==len(tasks)==120 and sum(v['files'] for v in rows)==2829,'inventory')
    return rows


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--create",action="store_true")
    args=p.parse_args()
    rows=run()
    path=P/"visibility.csv"
    if args.create:
        with path.open("xb") as f:f.write(csv_bytes(rows))
    check(path.read_bytes()==csv_bytes(rows),"screening changed")
    print(Counter(v["priority"] for v in rows),Counter(v["stage"] for v in rows))
