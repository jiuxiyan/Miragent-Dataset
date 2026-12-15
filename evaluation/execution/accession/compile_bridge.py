"""Map a packet to actual receipts and review projections with explicit fixture boundaries."""
from register import *
from first_review import packet
from intake import gate
LINKS=DATA/'compile'
DISPOSITIONS=keyed(PRIOR/'first-groups.csv')
ARMS=('old','reference','maintenance')

def inspect(create):
    rows=[]
    views=keyed(OUT/'P5.43/effective-views.csv')
    used=set()
    current=baseline_report()
    rows_at_cut=keyed(current['rows'],ids=IDS)
    scheduled=keyed(OUT/'P5.40/packets.csv')
    indexes=defaultdict(dict)
    for i,x in DISPOSITIONS.items():
        require(DEC[i]['scope_sha256']==x['scope_at_cut'] and not rows_at_cut[i]['signed'],'reopen after signed input')
        links=dict(a_id=i,group=x['group'],scope_at_cut=x['scope_at_cut'],signed=False,
             technical_check=x['technical_check'],usage_check=x['usage_check'],technical_packet=None,
             role='evaluator_only',current_handoff='none')
        indexes[x['group']][i]=links
        if i not in cohort(50):continue
        verified,inventory=packet(i)
        require(all(str(v)==scheduled[i][k]for k,v in verified.items()),'packet inventory changed')
        root=RECORDS/i
        doc=load(root/'packet.bulk.json')
        view=doc['visibility']
        viewed=fingerprint({n:b['sha256']for n,b in view['files'].items()})
        require(viewed==views[i]['current_digest'] and views[i]['release']=='withheld','unmatched reviewer view')
        origin=gate.checked(root,doc['change_origin'],True)
        changes={n:v['sha256']for n,v in doc['change'].items()}
        require(origin['changed']==changes and origin['human_review']=='pending','unrecognized origin or signoff')
        links.update(technical_packet=dict(location='macos/cases/'+i+'/packet.bulk.json',
            sha256=sha(original_bytes(root/'packet.bulk.json')),projection=viewed,
            current_inventory=fingerprint(inventory),receipt_references=[]))
        for cfg,p in doc['profiles'].items():
            cal=gate.checked(root,p['calibration'],True)
            trace=gate.checked(root,cal['read_trace'],True)
            require(len(trace['fixture_controls'])==len(trace['observed_controls'])==2 and
                trace['maintenance_change']==changes==cal['read_files'],'calibration boundaries')
            for sid,c in p['checks'].items():
                role=gate.checked(root,c['old'],True)['role']
                require(role in ('compile_target','legal_control','private_regression'),'unexpected role')
                category='type-checks' if i in {'A-119','A-075'}else 'library-checks'
                source=[]
                locks={}
                for arm in ARMS:
                    digests=trace['arm_receipts'][arm][sid]
                    require(len(digests)==3,'incomplete repetition')
                    records=[]
                    for turn,h in enumerate(digests,1):
                        f=PRIVATE/category/sid/arm/str(turn)/'receipt.json'
                        require(h not in used and sha(original_bytes(f))==h,'unbound or reused receipt')
                        used.add(h)
                        r=load(f)
                        require((r['a_id'],r['scenario_id'],r.get('arm',r.get('side')),r['round'])==(i,sid,arm,turn)
                            and r['client']==c['client']['sha256'] and r['matched']is True,'check identity')
                        rejected=role=='compile_target' and arm!='old'
                        require((r['exit_code']!=0)==rejected and (r.get('normal_exit') is None if role=='compile_target'
                            else r['normal_exit']==0),'observation contradicted')
                        for name,expected in r['evidence'].items():
                            require(Path(name).name==name and sha(original_bytes(f.parent/name))==expected,'changed raw evidence')
                        records.append(r)
                        source.append(dict(arm=arm,turn=turn,path=f.relative_to(STORE).as_posix(),sha256=h))
                    lock,={t['lock'] for t in records}
                    locks[arm]=lock
                require(locks['old']==locks['maintenance'],'lock changed in maintenance view')
                links['technical_packet']['receipt_references'].append(dict(role=role,profile=cfg,scenario=sid,records=source))
                rows.append(dict(a_id=i,profile=cfg,role=role,scenario=sid,old=3,reference=3,maintenance=3,
                    old_maintenance_lock_equal=True,reference_lock_equal=locks['reference']==locks['old'],
                    review_files=len(view['files']),changed_files=len(changes),projection_sha256=viewed,
                    source_map=fingerprint(source),independent_approval=0))
    require(len(used)==135,'incomplete three-arm bridge')
    compare({LINKS/(g+'.json'):encoded({'purpose':'evaluator review only','actual_delivery':False,'members':rec})
             for g,rec in indexes.items()},create)
    return rows

def render(rows):
    views=keyed(OUT/'P5.43/effective-views.csv')
    packets=keyed(OUT/'P5.40/packets.csv')
    require(len(rows)==len({r['scenario'] for r in rows})==len({r['source_map'] for r in rows})==15 and
           {r['a_id']for r in rows}==set(cohort(50)),'invalid checks')
    digest=[]
    for i in cohort(50):
        part=[r for r in rows if r['a_id']==i]
        q=packets[i]
        require(len(part)==int(q['required']) and
                Counter(r['role']for r in part)=={'compile_target':int(q['targets']),'legal_control':1,'private_regression':1}
                and all(int(r['review_files'])==int(views[i]['review_files'])and int(r['changed_files'])==int(q['edited_files'])
                and r['projection_sha256']==views[i]['current_digest']and str(r['old_maintenance_lock_equal'])=='True'
                and int(r['independent_approval'])==0 and all(int(r[a])==3 for a in ARMS) for r in part),
                'missing role, view or repeated arm')
        digest.append(dict(a_id=i,group=BASE[i]['group'],members=BASE[i]['group_members'],checks=len(part),
            raw_receipts=9*len(part),control_fixture_categories=2,actual_comparison_conditions=2,
            projection_files=int(q['review_files']),maintenance_files=int(q['edited_files']),
            technically_complete=True,usage='unknown',handoff='none',signed=False,active=False,
            next_step=DISPOSITIONS[i]['technical_check']))
    info=dict(**blocked(50,cohort(50)),groups=4,members=len(DISPOSITIONS),technical=4,
        checks=len(rows),raw_receipts=sum(r['raw_receipts']for r in digest),
        projection_files=sum(r['projection_files']for r in digest),
        changed_files=sum(r['maintenance_files']for r in digest),
        reference_lock_different=sum(str(r['reference_lock_equal'])!='True'for r in rows))
    return {'checks.csv':table(rows),'compiled.csv':table(digest),'summary.json':encoded(info)}

if __name__=='__main__':
    a=flags()
    save(50,render(inspect(a.create)if a.private else view(50,'checks.csv')),a.create)
    print(view(50,'summary.json'))
