"""Compare boundary-delimited path mentions within one original artifact. Never emit the paths."""
from register import *
from pathlib import PurePosixPath as Pure
GRAPHS=load(OUT/'P5.44/historical-graphs.csv')
def hit(path,data):
    return re.search(rb'''(?:^|[ "'(=\[\n\t])'''+re.escape(path.encode())+rb'''(?=$|[ /"'\n\t):\]])''',data)is not None

def inspect():
    from direct_reads import read
    from profile_cases import direct_links
    from historical_graphs import historical
    require(table(historical())==(OUT/'P5.44/historical-graphs.csv').read_bytes()and
        table(read())==(OUT/'P5.43/direct-inputs.csv').read_bytes() and
        table(direct_links())==(OUT/'P5.43/direct-links.csv').read_bytes(),'underlying archive evidence changed')
    rows=[]
    occurrences=Counter()
    for v in GRAPHS:
        i=v['a_id']
        h=v['object_sha256']
        ms=original(i)['members']
        origin,=[m for m in ms if m['sha256']==h]
        d=json.loads(blob(h))
        package,=[p for p in d['packages']if p['name']==TASKS[i]['crate']]
        subject=str(Pure(package['manifest_path']).parent)
        project=d['workspace_root']
        require(project!=subject and Pure(project).is_absolute() and Pure(subject).is_absolute(),'invalid roots')
        pool={m['sha256']for m in ms if m['sha256']!=EMPTY and m['artifact_id']==origin['artifact_id']
             and m['member'].endswith('.stderr') and 'raw_run_log'in m['roles']}
        matched={k for k in pool if hit(project,blob(k))and hit(subject,blob(k))}
        occurrences.update(matched)
        rows.append(dict(a_id=i,side=v['side'],metadata=h,distinct_candidates=len(pool),joint_mentions=len(matched),
            matches=fingerprint(sorted(matched)),process_proven=False))
    require(all(n==1 for n in occurrences.values()),'ambiguous path attribution')
    return rows

def render(rows):
    require(len(rows)==len(GRAPHS) and [r['metadata']for r in rows]==[r['object_sha256']for r in GRAPHS]
        and all(d['a_id']==g['a_id']and d['side']==g['side'] and 0<=int(d['joint_mentions'])<=int(d['distinct_candidates'])
        and str(d['process_proven'])=='False' and (int(d['joint_mentions'])==0)==(d['matches']==fingerprint([]))
        for d,g in zip(rows,GRAPHS)),'invalid metadata link')
    direct=keyed(OUT/'P5.43/direct-links.csv')
    release=keyed(out(52)/'release-check.csv')
    require(int(direct['A-091']['read_on_both'])==int(release['A-091']['same_path_changes'])==
            int(release['A-091']['exact_files'])==1 and int(release['A-091']['read_on_both'])==0,
            'main and original lock evidence conflated')
    roots=[r for r in load(MAC/'provenance/views.csv')if r['a_id']=='A-059']
    require(len(roots)==2 and all(r['root_match']=='conflict' for r in roots),'review project assignment')
    detail={i:{s:sum(int(r['joint_mentions'])for r in rows if r['a_id']==i and r['side']==s)
               for s in ('old','reference')}for i in ('A-061','A-048')}
    return {'path-links.csv':table(rows),'path-links.json':encoded(dict(same_artifact_joints=detail,
         A091_original_lock_only=1,A059_root_conflicts=len(roots),execution_identity_verified=0,formal_credit=0))}
if __name__=='__main__':
    a=flags()
    save(52,render(inspect()if a.private else view(52,'path-links.csv')),a.create)
    print(view(52,'path-links.json'))
