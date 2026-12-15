"""Walk the disclosed receipt references for the four retained technical packets, without initiating handoff."""
from core import *
import argparse

def refs(obj):
    if isinstance(obj,dict):
        if {'file','sha256'}<=set(obj):yield obj
        for v in obj.values():yield from refs(v)
    elif isinstance(obj,list):
        for v in obj:yield from refs(v)

def packet(i):
    from reconcile_macos import reference
    base=PRIVATE/'cases'/i
    doc=load(base/'packet.bulk.json')
    attachments=list(refs(doc))
    extra=base/'scenarios.bulk.json'
    if extra.exists():
        attachments.extend(refs(load(extra)))
    receipt_map={}
    reads=[]
    for cfg,v in doc['profiles'].items():
        record=load(base/v['calibration']['file'])
        attachments.extend(refs(record))
        for name,pair in v['checks'].items():
            for arm in ('old','reference'):
                r=load(base/pair[arm]['file'])
                require(r['side']==arm and r['scenario_id']==name and cfg==r['configuration'] and
                    r['identity']==doc['identity'] and r['verified'] is True and
                    r['infrastructure_failure'] is False and r['archive']==TASKS[i]['source_sha256' if arm=='old' else 'reference_sha256'],
                    'incorrect receipt binding')
                attachments.extend(refs(r))
                receipt_map[(name,arm)]=r
                reads.append((name,r['role'],arm,pair[arm]['sha256'],r['evidence']['sha256']))
    require(len({s[-1] for s in reads})==len(reads)==len({s[-2] for s in reads}), 'reused check')
    seen={}
    for a in attachments:
        raw=reference(base,a)
        require(sha(raw)==a['sha256'] and seen.setdefault(a['file'],a['sha256'])==a['sha256'],'attachment changed')
    inventory={}
    for f in sorted((base/'blobs').rglob('*')):
        require(f.resolve()==f,'indirect receipt')
        if f.is_dir():continue
        require(f.is_file() and f.stat().st_nlink==1,'non-file or aliased receipt')
        h=sha(f.read_bytes())
        require(h==f.name,'blob name mismatch')
        inventory[f.relative_to(base).as_posix()]=h
    stale=sorted(set(inventory)-set(seen))
    for name in stale:
        prior=load(base/name)
        now=receipt_map[(prior['scenario_id'],prior['side'])]
        require(i=='A-082' and set(prior)==set(now) and
                {k for k in prior if prior[k]!=now[k]}=={'contract'},'unaccounted evidence')
    counts=Counter(r[1] for r in reads if r[2]=='old')
    check=dict(a_id=i,profiles=len(doc['profiles']),required=len(reads)//2,
        targets=counts['compile_target'],public=counts['legal_control'],private=counts['private_regression'],
        arms=len(reads),edited_files=len(doc['change']),review_files=len(doc['visibility']['files']),
        referred=len(seen),files_in_store=len(inventory),outside_current_packet=len(set(inventory)-set(seen)),
        inventory_sha256=fingerprint(seen),receipts_sha256=fingerprint(sorted(reads)),
        scope_at_cut=DEC[i]['scope_sha256'])
    return check,seen

def collect():
    from intake import scan
    from release import validate
    report=scan()
    current=validate(report)
    require(not report['authority_sha256'] and all((current[i]['scope_sha256']==DEC[i]['scope_sha256']
        and current[i]['technical']==(DEC[i]['technical']=='True') and not current[i]['signed']
        and current[i]['handoff']=='none') for i in IDS),'new evidence requires a separate cut')
    rows=[]
    index={}
    for i in members(40):
        item,files=packet(i)
        require(len(current[i]['required'])==item['required'] and current[i]['technical'] and
                current[i]['findings']==['group_usage_unresolved_or_used'],'not waiting only for group and review')
        rows.append(item)
        index[i]=dict(accepted_as_submission=False,scope_at_cut=item['scope_at_cut'],files=files)
    return rows,index

def render(rows):
    pieces=keyed(rows,ids=members(40))
    baseline=keyed(MAC/'reconciliation/roster.csv',ids=IDS)
    require(len({r['receipts_sha256'] for r in rows})==len(rows),'reused pair set')
    for i,r in pieces.items():
        require(int(r['required'])==int(baseline[i]['required_pairs'])==sum(int(r[k]) for k in ['targets','public','private'])
            and int(r['arms'])==int(r['required'])*2 and r['scope_at_cut']==DEC[i]['scope_sha256']
            and int(r['files_in_store'])==int(r['outside_current_packet'])+int(r['referred']),'incomplete packet')
    member=[]
    for group in load(OUT/'P5.39/groups.csv'):
        if group['priority']!='首批':continue
        for i in group['members'].split():
            d=DEC[i]
            member.append(dict(group=group['group'],a_id=i,track=d['track'],technical=d['technical'],
                usage=d['usage'],handoff=d['handoff'],signed=d['signed'],state=d['decision'],
                needs='整组用途、真实交接、独立决定' if i in pieces else '整组用途、本题有效处置、另补运行期技术证据',
                unblocks=group['technical'],technical_batch=ROSTER[i]['batch']))
    require(len(member)==6 and {m['a_id'] for m in member}==set(load(MAC/'reconciliation/summary.json')['first_group_members']),
        'wrong group membership')
    total={k:sum(int(r[k]) for r in rows) for k in ['required','targets','public','private','arms','edited_files',
                                                        'review_files','referred','files_in_store','outside_current_packet']}
    total.update(technical=len(rows),group_members=len(member),awaiting_use=4,submitted=0,ready=0,approved=0,frozen=0)
    return {'packets.csv':table(rows),'members.csv':table(member),'summary.json':encoded(total)}

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--private',action='store_true')
    ap.add_argument('--create',action='store_true')
    args=ap.parse_args()
    require(not args.create or args.private,'controlled receipts required')
    if args.private:
        rows,index=collect()
        compare({CONTROL/'review-file-index.json':encoded(index)},args.create)
    else:rows=load(OUT/'P5.40/packets.csv')
    output(40,render(rows),args.create)
    print(load(OUT/'P5.40/summary.json'))
