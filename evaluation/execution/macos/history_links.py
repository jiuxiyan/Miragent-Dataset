"""Associate archived entries with their nearest Cargo manifest and check digest links in receipts."""
import argparse
from collections import Counter,defaultdict
import json
from pathlib import PurePosixPath
import re
import sys

from catalog import (EV,EX,HERE,PRIVATE,STORE,compare,encoded,endpoints,fingerprint,keyed,load,queue,
                     require,sha,table)
from provenance import blob
sys.path.insert(0,str(EV))
from project_audit import inspect_project

OUT=HERE/'provenance'
EMPTY=sha(b'')
HASH=re.compile(rb'(?<![0-9a-f])[0-9a-f]{64}(?![0-9a-f])')


def inspect(i,t):
    ix=load(STORE/'cases'/i/'index.json')
    require(ix['case_id']==t['case_id'],'wrong original case')
    roles=defaultdict(set)
    names={}
    entries=defaultdict(set)
    for x in ix['members']:
        key=(x['artifact_id'],x['member'])
        require(names.setdefault(key,x['sha256'])==x['sha256'],'ambiguous member')
        if x['sha256']!=EMPTY:
            for role in x['roles']:roles[role].add(x['sha256'])
    for x in ix['members']:
        if 'harness_entry' not in x['roles']:continue
        path=PurePosixPath(x['member'])
        a=x['artifact_id']
        for root in path.parents:
            if (a,str(root/'Cargo.toml')) in names:
                entries[a,root].add((str(path.relative_to(root)),x['sha256']))
                break
    groups=defaultdict(set)
    expected=keyed(ix['projects'],'view_sha256')
    by_side=defaultdict(set)
    for (a,root),rows in entries.items():
        m=names[a,str(root/'Cargo.toml')]
        lock=names.get((a,str(root/'Cargo.lock')))
        meta=inspect_project(t,blob(m),blob(lock) if lock else None,str(root))
        code=sha(json.dumps([m,lock,sorted(rows),meta],sort_keys=True).encode())
        binding=meta['binding']
        require(code in expected and expected[code]['binding']==binding,'manifest binding drift '+i)
        groups[code].add((a,str(root)))
        by_side[binding].update(h for rel,h in rows if h!=EMPTY)
    require(set(expected)==set(groups) and all(groups[k]=={(v['artifact_id'],v['root']) for v in r['instances']}
             for k,r in expected.items()),'unaccounted instance '+i)
    for h in roles['harness_entry']:blob(h)
    # Text co-occurrence inside a metadata object is only a lead. Never infer a run or an approval.
    detail=Counter()
    for h in roles['audit_or_receipt']:
        data=blob(h)
        if t['case_id'].encode() not in data:continue
        detail['same_label']+=1
        refs={x.decode() for x in HASH.findall(data)}
        entry=refs&roles['harness_entry']
        log=refs&roles['raw_run_log']
        if entry:detail['with_entry']+=1
        if log:detail['with_log']+=1
        if entry and log:detail['both']+=1
    return dict(a_id=i,old_entries=len(by_side['old']),reference_entries=len(by_side['reference']),
                common_entries=len(by_side['old']&by_side['reference']),
                other_entries=len(set().union(*(v for k,v in by_side.items() if k not in ('old','reference')))),
                distinct_original_entries=len(roles['harness_entry']),shared_control_labels=len(roles['harness_entry']&
                roles['functional_test']),archives_with_manifest=len({a for a,root in entries}),
                views=len(expected),instances=sum(map(len,groups.values())),distinct_receipts=len(roles['audit_or_receipt']),
                same_label=detail['same_label'],entry_links=detail['with_entry'],log_links=detail['with_log'],
                co_occurring_links=detail['both'],explicit_p4_receipt_rows=sum(int(r['rows']) for r in
                PREV if r['a_id']==i),new_execution_claims=0),roles


PREV=load(EX/'p4/materials/receipts.csv')


def collect():
    tasks=endpoints(private=True)
    rows=[]
    roles={}
    for i in queue():
        row,roles[i]=inspect(i,tasks[i])
        rows.append(row)
    grouped=defaultdict(list)
    for i,r in queue().items():grouped[r['isolation_group']].append(i)
    pairs=[]
    from itertools import combinations
    for g,ids in grouped.items():
        for a,b in combinations(sorted(ids),2):
            ca,cb=tasks[a],tasks[b]
            labels={field:len(roles[a][field]&roles[b][field]) for field in
                    ('harness_entry','functional_test','raw_run_log','audit_or_receipt')}
            pairs.append(dict(isolation_group=g,first=a,second=b,same_package=ca['crate']==cb['crate'],
                first_pair=ca['version']+' / '+ca['reference_endpoint'],second_pair=cb['version']+' / '+cb['reference_endpoint'],
                common_release_bytes=len({ca['source_sha256'],ca['reference_sha256']}&
                                         {cb['source_sha256'],cb['reference_sha256']}),
                **labels,combined_score='undecided'))
    return rows,pairs


def verify(rows,pairs,create):
    q=queue()
    require(set(keyed(rows))==set(q) and sum(int(x['views']) for x in rows)==260,'inventory mismatch')
    require(all(int(x['common_entries'])<=min(int(x['old_entries']),int(x['reference_entries'])) and
                int(x['new_execution_claims'])==0 for x in rows),'unsupported overlap')
    need={(a,b) for a in q for b in q if a<b and q[a]['isolation_group']==q[b]['isolation_group']}
    require(len(need)==len(pairs) and {(x['first'],x['second']) for x in pairs}==need,'incomplete group comparisons')
    info=dict(cases=len(rows),views=sum(int(x['views']) for x in rows),instances=sum(int(x['instances']) for x in rows),
              paired_source_cases=sum(int(x['common_entries'])>0 for x in rows),
              common_metadata_leads=sum(int(x['co_occurring_links'])>0 for x in rows),
              group_pairs=len(pairs),inferred_decisions=0)
    compare({OUT/'entries.csv':table(rows),OUT/'common.csv':table(pairs),OUT/'entries.json':encoded(info)},create)
    print(info)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--create',action='store_true')
    ap.add_argument('--private',action='store_true')
    opt=ap.parse_args()
    require(opt.private or not opt.create,'original records needed')
    result=collect() if opt.private else (load(OUT/'entries.csv'),load(OUT/'common.csv'))
    verify(*result,opt.create)
