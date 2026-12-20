"""Report which comparisons differ only by project naming, without modifying Cargo inputs or decisions."""
from project_pairs import *
def inspect():
    hashes={}
    for i in FIRST:
        for p in original(i)['projects']:
            if p['layout']!='direct'or p['lock_state']!='linked' or p['binding']not in ('old','reference'):continue
            hashes[i,p['view_sha256']]=schema(i,blob(p['manifest_sha256']),blob(p['lock_sha256']),p['binding'],True)[0]
    rows=[]
    for r in view(53,'cross-check.csv'):
        i=r['a_id']
        equal=hashes[i,r['old']]==hashes[i,r['reference']]
        if r['all_declared_checks_match']=='True':label='same_except_direct_locator'
        elif r['same_nonempty_entry_set']!='True':label='entry_set_differs'
        elif not equal or r['same_declarations']!='True':label='other_manifest_difference'
        elif r['same_other_packages']!='True':label='other_package_difference'
        else:label='root_name_and_direct_locator'
        rows.append(dict(a_id=i,old=r['old'],reference=r['reference'],same_after_root_name_check=equal,
            first_difference=label,credit=0))
    return rows
def render(rows):
    record=view(53,'cross-check.csv')
    require(len(rows)==len(record),'lost pairs')
    for x,r in zip(rows,record):
        require(all(x[k]==r[k]for k in ('a_id','old','reference'))and int(x['credit'])==0,'wrong pair identities')
        exact=r['all_declared_checks_match']=='True'
        near=not exact and str(x['same_after_root_name_check'])=='True'and all(r[k]=='True'for k in
                ('same_nonempty_entry_set','same_declarations','same_other_packages'))
        require(exact==(x['first_difference']=='same_except_direct_locator')and
                near==(x['first_difference']=='root_name_and_direct_locator'),'unsupported similarity')
    counts=Counter(r['first_difference']for r in rows)
    ids={k:sorted({r['a_id']for r in rows if r['first_difference']==k})for k in counts}
    return {'names.csv':table(rows),'names.json':encoded(dict(pairs=dict(counts),cases=ids,renamed=0))}
if __name__=='__main__':
    opt=flags()
    save(53,render(inspect()if opt.private else view(53,'names.csv')),opt.create)
    print(view(53,'names.json')['pairs'])
