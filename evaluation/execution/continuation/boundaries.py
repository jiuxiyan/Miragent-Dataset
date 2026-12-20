"""Compare identifiers and normalized token fingerprints, never emit source text or a score."""
from core import *
from functools import lru_cache
from pathlib import PurePosixPath
from itertools import combinations
import argparse

def normalized(data):
    from visibility import PARSER,tokens
    root=PARSER.parse(data).root_node
    if root.has_error:return None
    seq=[(t,sha(b)) for t,b in tokens(root,set())]
    return fingerprint(seq) if seq else None

def project_entries(ix):
    roots={}
    for p in ix['projects']:
        for rec in p['instances']:
            loc=rec['artifact_id'],rec['root']
            require(roots.setdefault(loc,p['binding'])==p['binding'],'ambiguous archived project')
    sides=defaultdict(set)
    for m in ix['members']:
        if m['sha256']==EMPTY or 'harness_entry' not in m['roles']:continue
        for parent in PurePosixPath(m['member']).parents:
            pair=m['artifact_id'],str(parent)
            if pair in roots:
                sides[roots[pair]].add(m['sha256'])
                break
    return sides

def collect():
    from intake import gate
    from normal import collect as approved_pair
    norm=lru_cache(None)(lambda h:normalized(blob(h)))
    def normset(items):
        return {code for h in items if (code:=norm(h)) is not None}
    src=gate.production()[3]
    old=keyed(MAC/'provenance/entries.csv',ids=IDS)
    query={}
    result=[]
    indices=defaultdict(set)
    cross=defaultdict(set)
    for i,q in ROSTER.items():
        ix=original(i)
        byrole=defaultdict(set)
        for m in ix['members']:
            if m['sha256']==EMPTY:continue
            for k in m['roles']:byrole[k].add(m['sha256'])
        entries=byrole['harness_entry']
        normal=byrole['functional_test']
        sides=project_entries(ix)
        require(all(len(sides[side])==int(old[i][side+'_entries']) for side in ['old','reference']),
                'project entry boundary mismatch '+i)
        n_entries=normset(entries)
        n_normal=normset(normal)
        clients={}
        if (PRIVATE/'clients'/i).is_dir():
            clients={k:normalized(b) for k,b in approved_pair(i).items()}
            require(len(clients)==2 and all(clients.values()),'client fingerprint missing '+i)
        for k,h in clients.items():indices[h].add((i,k))
        for h in n_entries:cross[h].add(i)
        test=set(clients.values())
        result.append(dict(a_id=i,group=q['isolation_group'],originals=len(entries),
            parse_or_empty_skipped=sum(norm(h) is None for h in entries),normalized_entries=len(n_entries),
            old_ref_common=len(sides['old']&sides['reference']),
            normalized_old_ref_common=len(normset(sides['old'])&normset(sides['reference'])),
            control_entry_common=len(entries&normal),normalized_control_entry_common=len(n_entries&n_normal),
            selected_control_files=len(clients),distinct_selected=len(test),
            control_matches_own_entry=len(test&n_entries),control_matches_archived_test=len(test&n_normal)))
        query[i]=dict(entries=n_entries,commits=set(src[i]['fix_commits']),patch_objects=byrole['reference_fix_patch'],
             client_tokens=test,packages={ix['source_sha256'],ix['reference_sha256']})
    for row in result:
        i=row['a_id']
        row['also_matches_other_control']=len({j for h in query[i]['client_tokens'] for j,_ in indices[h] if j!=i})
        row['also_matches_other_entry']=len({j for h in query[i]['client_tokens'] for j in cross[h] if j!=i})
    pairs=[]
    for k,g in GROUPS.items():
        for a,b in combinations(sorted(g['members'].split()),2):
            shared={col:len(query[a][col]&query[b][col]) for col in query[a]}
            boundary='分轨判断，不可跨轨合并' if OLD[a]['track']!=OLD[b]['track'] else (
                '同发行与登记提交，缺入口须逐题补原件' if shared['commits'] and not query[a]['entries'] and not query[b]['entries']
                else '同发行，提交与入口分别核定' if shared['packages']==2 else '同组核用途，逐题核独立目标')
            pairs.append(dict(group=k,first=a,second=b,**shared,review=boundary,decision='undecided'))
    return result,pairs

def render(rows,pairs):
    by=keyed(rows,ids=IDS)
    previous=keyed(MAC/'provenance/entries.csv',ids=IDS)
    expected={(g,a,b) for g,r in GROUPS.items() for a,b in combinations(sorted(r['members'].split()),2)}
    require({(p['group'],p['first'],p['second']) for p in pairs}==expected and len(pairs)==len(expected),'pair omission')
    for i,r in by.items():
        require(r['group']==ROSTER[i]['isolation_group'] and
            int(r['originals'])==int(previous[i]['distinct_original_entries']) and
            int(r['old_ref_common'])==int(previous[i]['common_entries']) and
            int(r['control_entry_common'])==int(previous[i]['shared_control_labels']) and
            0<=int(r['distinct_selected'])<=int(r['selected_control_files'])<=2,'incorrect boundary '+i)
    stats=dict(ids=len(rows),groups=len({p['group'] for p in pairs}),pairs=len(pairs),
               with_both_releases_in_common=sum(int(x['packages'])==2 for x in pairs),
               with_shared_commits=sum(int(x['commits'])>0 for x in pairs),
               same_entry_tokens=sum(int(x['entries'])>0 for x in pairs),
               same_control_tokens=sum(int(x['client_tokens'])>0 for x in pairs),
               client_pairs=sum(int(r['selected_control_files'])==2 for r in rows),
               duplicate_clients=sum(int(r['distinct_selected'])!=int(r['selected_control_files']) for r in rows),
               shared_client_other_case=sum(int(r['also_matches_other_control'])>0 for r in rows),
               shared_client_original=sum(int(r['control_matches_own_entry'])+int(r['also_matches_other_entry'])>0 for r in rows),
               historical_role_overlap=sum(int(r['normalized_control_entry_common'])>0 for r in rows),
               unparsed_or_empty_instances=sum(int(r['parse_or_empty_skipped']) for r in rows),
               pair_decisions=0)
    require(all(r['decision']=='undecided' for r in pairs),'no independent decisions in this cut')
    return {'roles.csv':table(rows),'pairs.csv':table(pairs),'boundaries.json':encoded(stats)}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--private',action='store_true')
    p.add_argument('--create',action='store_true')
    args=p.parse_args()
    require(not args.create or args.private,'archive and client inputs required')
    loc=OUT/'P5.42'
    data=collect() if args.private else (load(loc/'roles.csv'),load(loc/'pairs.csv'))
    output(42,render(*data),args.create)
    print(load(loc/'boundaries.json'))
