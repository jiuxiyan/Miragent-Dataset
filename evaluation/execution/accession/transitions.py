"""Read-only intake changes. Forecast effects of current evidence without writing a credential or issuing a release."""
from register import *
import rolling as rr
from intake import gate
from admission_inputs import NAMES

def classify(receipts,digests,authority,decisions,root):
    records=[]
    for key,name in rr.AUTHOR_FILES.items():
        proofs=authority.get(key,{})
        for i,d in decisions.items():
            doc=proofs.get(i)
            actual=digests.get('active/'+i+'/'+name)
            if not actual and not doc:continue
            if not doc:state='not_attested'
            elif doc['sha256']in authority['revoked']:state='revoked'
            else:
                require(actual==doc['sha256'],'unreconciled attestation')
                if key=='usage':
                    state='acknowledged_'+d['usage']
                else:
                    record=gate.checked(root/i,dict(file=name,sha256=actual),True)
                    if record['seal']!=d['scope_sha256']:state='prior_scope'
                    elif key=='handoffs':
                        require(d['handoff_sha256']==actual and d['handoff']==record['state'],'delivery drift')
                        state=record['state']
                    elif record.get('catalog_sha256',receipts['catalog'])!=receipts['catalog']:
                        state='prior_catalog'
                    elif d['signed']=='True':
                        require(d['decision_sha256']==actual,'decision drift')
                        state='active_'+d['decision']
                    else:
                        require(record['decision']in gate.SCORE and i not in receipts['independent']['tasks'],
                              'unexplained signed record')
                        state='awaiting_group'
            records.append(dict(a_id=i,role=key,state=state))
    return records

def evidence(root,ids,old=None):
    require(root.resolve()==root,'unsafe evidence path')
    heads={}
    for scope,base in [('active',root),('archive',old)]:
        if not base:continue
        for i in sorted(ids):
            for name in NAMES:
                f=base/i/name
                if f.exists()or f.is_symlink():heads[scope+'/'+i+'/'+name]=sha(original_bytes(f))
    return heads

def movement(prior,proposed,trusted):
    require(all(key==d['task_id']for items in (prior,proposed)for key,d in items.items()),'invalid task id')
    require(trusted or not proposed,'untrusted approvals')
    if prior and not trusted:
        return dict(previous=len(prior),proposed=None,added=[],removed=[],revised=[],unchanged=[],
                   unverifiable=sorted(prior),net=None,action='need_current_authority')
    old=set(prior);new=set(proposed)
    unchanged={i for i in old&new if prior[i]==proposed[i]}
    revised=(old&new)-unchanged
    if not new:
        action='suspend_previous'if old else 'candidate_only'
    elif not old:action='first_release_review'
    elif old==new==unchanged:action='same_representatives'
    else:action='increment_review'
    return dict(previous=len(old),proposed=len(new),added=sorted(new-old),removed=sorted(old-new),
               revised=sorted(revised),unchanged=sorted(unchanged),unverifiable=[],net=len(new)-len(old),action=action)

def compare_intake(receipts,files,root,authority,heads,prior=None,baseline=None):
    require(receipts['clean_builds']==2 and receipts['compared_files']==12 and
          receipts['version_digest']==sha(files['digests.json'])and receipts['summary']==rr.json_bytes(files['summary.json'])
          and receipts['summary']['state']=='candidate_only'and not rr.csv_rows(files['scored.csv'])
          and all(sha(files[n])==v for n,v in rr.json_bytes(files['digests.json']).items()),'incorrect preview')
    live_rows=keyed(rr.csv_rows(files['decisions.csv']))
    approved=keyed(rr.csv_rows(files['approved.csv']),'task_id')
    require(sorted(approved)==receipts['independent']['tasks']and
            not receipts['summary']['frozen_tasks'] and len(approved)==receipts['summary']['authorized_tasks'],
            'miscounted preview')
    expected=fingerprint(authority)if any(authority.get(k)for k in (*rr.AUTHOR_FILES,'revoked'))else None
    require(expected==receipts['summary']['applied_authority']and
            (not baseline or set(live_rows)==set(baseline)),'authority or membership drift')
    docs=classify(receipts,heads,authority,live_rows,root)
    pending=defaultdict(list)
    for item in docs:pending[item['a_id']].append(item['role']+'='+item['state'])
    entries=[];groups=defaultdict(list)
    for i,d in live_rows.items():
        groups[d['isolation_group']].append(i)
        entries.append(dict(a_id=i,group=d['isolation_group'],track=d['track'],usage=d['usage'],technical=d['technical'],
               ready=d['ready'],handoff=d['handoff'],signed=d['signed'],decision=d['decision'],representative=d['task_id'],
               scope_changed=bool(baseline and baseline[i]['scope_sha256']!=d['scope_sha256']),
               validated_documents=' '.join(pending[i]),counts_as_approved=i in approved))
    cleared=sorted(g for g,members in groups.items()if all(live_rows[i]['usage']=='unused'for i in members))
    require(len(cleared)==receipts['groups_cleared'] and len(groups)==receipts['summary']['groups'],'group total mismatch')
    comparison=movement(prior or {},approved,bool(expected))
    result=dict(scope=receipts['scope'],prior_comparison=comparison,current_authority_applied=bool(expected),
        preview_only=True,release_written=False,clean_rebuilds=receipts['clean_builds'],compared_files=receipts['compared_files'],
        release_digest=receipts['version_digest'],candidate_scope_digest=receipts['seals'],catalog=receipts['catalog'],
        cases=len(live_rows),groups=len(groups),cleared_groups=cleared,credential_states=dict(Counter(x['state']for x in docs)),
        document_kinds=dict(Counter(k.split('/')[-1]for k in heads)),input_documents=fingerprint(heads),
        changed_scope=sorted(d['a_id']for d in entries if d['scope_changed']),
        records_pending=[x for x in docs if x['state']in {'prior_scope','prior_catalog','awaiting_group','not_attested','revoked'}],
        proposed_authorized=len(approved),minimum_remaining_after_valid_freeze=max(0,114-len(approved)),
        by_track=receipts['summary']['track_counts'])
    return entries,result

def prior_snapshot(path):
    if path is None:return {},DEC
    require(path.resolve()==path and re.fullmatch(r'v[1-9]\d*\.\d+',path.name),'expected a formal predecessor')
    prior=rr.release.previous(path)
    require(prior and set(prior)<=IDS and load(path/'approved.csv')==load(path/'scored.csv') and
            len(prior)==load(path/'summary.json')['frozen_tasks'],'previous cohort mismatch')
    return prior,keyed(path/'decisions.csv',ids=IDS)

def recheck(authority=None,pin=None,previous=None):
    require(bool(authority)==bool(pin),'both authority and independent digest required')
    if authority:
        authority=authority.absolute()
        require(authority.resolve()==authority and STORE not in authority.parents and authority.is_file(),
                'authority must be independently held')
    if previous:previous=previous.absolute()
    prior,before=prior_snapshot(previous)
    existing=evidence(RECORDS,IDS,STORE/'cases')
    att=gate.trust(authority,pin,RECORDS)
    # This is a temporary build, not a new candidate or a formal version.
    receipts,files=live(V5.name,authority,pin)
    entries,result=compare_intake(receipts,files,RECORDS,att,existing,prior,before)
    require(att==gate.trust(authority,pin,RECORDS)and existing==evidence(RECORDS,IDS,STORE/'cases')and
             (prior,before)==prior_snapshot(previous),'inputs changed during comparison')
    return entries,result

def historic(entries,result):
    base=view(49,'inputs.json')
    old=view(58,'double-build.json')
    by=keyed(entries,ids=IDS)
    require(result['scope']==SCOPE and result['preview_only']and not result['release_written']
        and result['release_digest']==old['version_digest']and result['candidate_scope_digest']==old['seals']
        and result['catalog']==old['catalog']and result['input_documents']==base['file_set']and
        result['document_kinds']==base['files']and result['prior_comparison']==movement({},{},False)
        and not any(result[k]for k in ('current_authority_applied','credential_states','proposed_authorized',
               'records_pending','changed_scope','cleared_groups'))and result['cases']==len(by)==120
        and result['groups']==109 and result['minimum_remaining_after_valid_freeze']==114 and
        result['by_track']==old['summary']['track_counts']and result['clean_rebuilds']==2 and result['compared_files']==12,
        'new intake requires live assessment')
    for i,t in by.items():
        require(all(t[k]==DEC[i][k]for k in ('technical','ready','track','handoff','signed','usage','decision'))
            and t['group']==BASE[i]['group']and str(t['scope_changed'])==str(t['counts_as_approved'])=='False'and
            not t['representative'] and not t['validated_documents'],'different case status')
    return {'snapshot.csv':table(entries),'summary.json':encoded(result)}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--live',action='store_true')
    p.add_argument('--private',action='store_true')
    p.add_argument('--create',action='store_true')
    p.add_argument('--authority',type=Path)
    p.add_argument('--authority-sha256')
    p.add_argument('--previous',type=Path)
    a=p.parse_args()
    if a.live:
        require(not a.create and not a.private,'live comparison is read-only')
        entries,r=recheck(a.authority,a.authority_sha256,a.previous)
        sys.stdout.buffer.write(encoded(r))
    else:
        require(not any([a.authority,a.authority_sha256,a.previous])and (not a.create or a.private),'use --live for current inputs')
        data=recheck()if a.private else(view(63,'snapshot.csv'),view(63,'summary.json'))
        save(63,historic(*data),a.create)
        print('verified unchanged snapshot of',len(data[0]),'cases')
