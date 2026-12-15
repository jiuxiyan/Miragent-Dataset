"""Separate historical references from equally configured projects. Never promote a lock by name."""
from project_pairs import *
from project_map import data_for,prior_controls
from unbound import LOCKS
FOCUS=[i for i in cohort(54)if BASE[i]['phase']=='P5.44']

def content(h):
    return data_for(h) if (LOCKS/h).is_file()else blob(h)

def observed():
    prior=prior_controls()
    extra=load(CONTROL/'same-root.json')
    published=keyed(OUT/'P5.44/links.csv','key')
    details=[]
    for i in FOCUS:
        manifests=original(i)['projects']
        old=pairings(i)
        prev={(m,k)for j,side,m,k in prior if j==i and side=='reference'}
        other=defaultdict(set)
        for key,r in extra.items():
            if r['a_id']!=i or r['side']!='reference':continue
            require(key==fingerprint([i,'reference',r['manifest'],r['lock'],'same-member-identity']) and
                   fingerprint(r['locations'])==published[key]['locations_digest'],'unassigned root drift')
            for art,root,rel,h in r['locations']:other[r['manifest'],r['lock']].add((rel,h))
        require(len(prev|other.keys())==int(BASE[i]['reference_candidates']),'changed candidate population')
        for m,k in sorted(prev|other.keys()):
            locator=schema(i,content(m),content(k),'reference')
            relaxed=schema(i,content(m),content(k),'reference',True)
            possible=[]
            for view in manifests:
                h=view['view_sha256']
                if h not in old or view['binding']!='old':continue
                arm,entries,values=old[h]
                root=schema(i,blob(view['manifest_sha256']),blob(view['lock_sha256']),'old',True)
                paired=bool(other.get((m,k),set())&entries)
                possible.append((h,values==locator,root==relaxed,locator[1]==values[1],locator[2]==values[2],paired))
            require(possible,'no primary project')
            # All predicates for a match must hold on ONE old project, never on different arms.
            details.append(dict(a_id=i,reference_key=fingerprint([i,m,k]),old_views=len(possible),
                prior=int((m,k)in prev),anchored=int((m,k)in other),direct_match=sum(v[1]for v in possible),
                root_relaxed_match=sum(v[2]for v in possible),other_packages_match=sum(v[3]for v in possible),
                declaration_match=sum(v[4]for v in possible),same_path_entry=sum(v[5]for v in possible),
                strict_with_entry=sum(v[1]and v[5]for v in possible),name_relaxed_with_entry=sum(v[2]and v[5]for v in possible),
                checks=fingerprint(sorted(possible)),execution_confirmed=False))
    return details

def summarize(details):
    require(len(details)==len({r['reference_key']for r in details}) and {r['a_id']for r in details}<=set(FOCUS),
            'unexpected candidate')
    for v in details:
        n=lambda k:int(v[k])
        require(str(v['execution_confirmed'])=='False'and max(n('prior'),n('anchored'))==1
                and 0<=n('strict_with_entry')<=n('name_relaxed_with_entry')<=n('same_path_entry')<=n('old_views')
                and n('strict_with_entry')<=n('direct_match')<=n('root_relaxed_match')<=min(n('other_packages_match'),
                n('declaration_match'))<=n('old_views')and n('name_relaxed_with_entry')<=n('root_relaxed_match'),
                'inconsistent comparison')
    main_checks=keyed(OUT/'P5.43/results.csv')
    cases=[]
    for i in cohort(54):
        d=[v for v in details if v['a_id']==i]
        matches=lambda k:sum(int(v[k])>0 for v in d)
        if i in FOCUS:
            require(len(d)==int(BASE[i]['reference_candidates']),'lost alternative')
            judgement=('no_reference_project'if not d else 'same_settings_and_entry_lead' if matches('strict_with_entry')
                else 'compare_root_name' if matches('name_relaxed_with_entry') else 'requires_source_proof')
        elif i in main_checks:judgement=main_checks[i]['primary']
        else:judgement=BASE[i]['G4_review']
        cases.append(dict(a_id=i,batch=state(i),prior_phase=BASE[i]['phase'],reference_candidates=len(d)if i in FOCUS else '',
             strict=matches('direct_match'),same_entry_and_settings=matches('strict_with_entry'),
             after_root_comparison=matches('root_relaxed_match'),status=judgement,
             additional_normal=BASE[i]['additional_normal'],next_review=ask(i),formal_credit=0))
    summary=dict(cases=len(cases),project_scope=len(FOCUS),candidate_cases=len({x['a_id']for x in details}),
        candidates=len(details),same_settings=sorted({v['a_id']for v in details if int(v['direct_match'])}),
        same_settings_and_entry=sorted({v['a_id']for v in details if int(v['strict_with_entry'])}),
        with_root_relaxed_comparison=sorted({v['a_id']for v in details if int(v['root_relaxed_match'])}),
        categories=dict(Counter(r['status']for r in cases)),original_process_confirmed=0)
    return {'project-comparisons.csv':table(details),'review.csv':table(cases),'scope.json':encoded(summary)}

if __name__=='__main__':
    a=flags()
    save(54,summarize(observed()if a.private else view(54,'project-comparisons.csv')),a.create)
    print(view(54,'scope.json'))
