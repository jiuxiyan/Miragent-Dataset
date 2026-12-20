"""P5.27. A separate, read-only evaluator scope using the archived G1-G6 validators."""
import argparse
from collections import Counter
from datetime import datetime
import importlib.util
from pathlib import Path
import re
import sys

from catalog import (BASE, EX, HERE, HOST, IDS, PRIVATE, ROOT, SCOPE, STORE, V4,
                     compare, encoded, endpoints, fingerprint, keyed, load, require, sha)

LEGACY=EX/'bulk/intake'
sys.path.insert(0,str(LEGACY))
# Isolate the scope constant in this private module instance. Never edit the old validator,
# change its production defaults, or make a new authority valid for any legacy release.
_spec=importlib.util.spec_from_file_location('macos_packet_checks', LEGACY/'check.py')
gate=importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gate)
gate.SCOPE=SCOPE
BASE_TECHNICAL=gate.technical
TARGET=gate.TARGET
RECORDS=PRIVATE/'cases'


def platform():
    meta=load(HERE/'environment.json')
    require(fingerprint(meta)==load(HERE/'baseline.json')['environment'], 'profile changed')
    return dict(target=meta['host'],platform_sha256=fingerprint(meta),toolchain=meta['rustc'][0])


def mac_technical(root,source,identity,local,fixed,doc,inventory):
    pinned=platform()
    for profile in doc['profiles'].values():
        require(all(profile['environment'].get(k)==v for k,v in pinned.items()),'not the locked macOS profile')
    required,proofs=BASE_TECHNICAL(root,source,identity,local,fixed,doc,inventory)
    # A witness, diagnostic, and maintenance origin must stay evaluator-only.
    hidden={doc[k]['sha256'] for k in ('witness','original_report','change_origin')}
    view=doc['visibility']
    visible={a['sha256'] for a in [view['diagnostic'],*view['retrieval'],*view['files'].values()]}
    public_clients=set()
    private_clients=set()
    for p in doc['profiles'].values():
        for sid,c in p['checks'].items():
            (public_clients if local[sid]['role']=='legal_control' else private_clients).add(c['client']['sha256'])
    require(not (visible & (private_clients|hidden) or public_clients & private_clients),'visibility overlap')
    return required,proofs


gate.technical=mac_technical


def inputs(root,init=False):
    require(root==RECORDS and root.absolute()==root.resolve() and ROOT not in root.parents,'controlled store only')
    cases=endpoints(private=True)
    baseline=load(HERE/'baseline.json')
    for name,h in baseline['input_sha256'].items():
        require(sha((EX.parent/name).read_bytes())==h,'scope input changed')
    tasks,scenes,matrix,sources=gate.production()
    require(all(all(t[k]==cases[t['a_id']][k] for k in gate.FIELDS) for t in tasks),'history mismatch')
    complete=load(V4/'scenarios.csv')
    scene_index=keyed(complete,'scenario_id')
    require(len(complete)==134 and all(scene_index[s['scenario_id']]==s for s in scenes),'catalog is not append-only')
    require(len(matrix)==23,'changed profile contract')
    for i in sorted(IDS):
        old=STORE/'cases'/i/'index.json'
        dest=root/i/'index.json'
        require(old.resolve()==old and dest.resolve()==dest,'indirect index')
        if init and not dest.exists():
            dest.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
            with dest.open('xb') as stream:
                stream.write(old.read_bytes())
        require(dest.is_file() and dest.read_bytes()==old.read_bytes(),'index mismatch '+i)
    return list(cases.values()),complete,matrix,sources


def certify_handoffs(root,authority,result,records):
    proofs=authority.get('handoffs',{})
    rows=keyed(result['rows'])
    require(set(proofs)<=set(rows),'foreign handoff')
    seen=set()
    for i,r in rows.items():
        r['handoff']='none'
        r['handoff_sha256']=''
        r['decision_sha256']=''
        r['objective_sha256']=''
        if r['signed']:
            r['decision_sha256']=authority['decisions'][i]['sha256']
        if i in proofs:
            ref=proofs[i]
            digest=ref['sha256']
            if digest not in authority['revoked']:
                require(gate.valid_hash(digest) and digest not in seen,'handoff reuse')
                seen.add(digest)
                receipt=gate.checked(root/i,dict(file='handoff.mac.json',sha256=digest),True)
                require(receipt['scope']==result['scope'] and receipt['a_id']==i,'handoff identity')
                require(datetime.fromisoformat(receipt['at'].replace('Z','+00:00')).tzinfo is not None,
                        'timestamp with timezone required')
                require(receipt['state'] in ('submitted','returned') and gate.text(receipt['basis']),
                        'handoff status')
                gate.review.artifact(root/i,receipt['evidence'])
                if receipt['seal']==records[i]['seal']:
                    require(records[i]['technical'] and not any(x=='group_usage_unresolved_or_used'
                            for x in r['findings']), 'handoff without scope')
                    r['handoff']=receipt['state']
                    r['handoff_sha256']=digest
        if r['decision'] in gate.SCORE:
            require(r['handoff']=='submitted','approved task lacks authenticated handoff')
            current=gate.checked(root/i,dict(file='decision.bulk.json',sha256=r['decision_sha256']),True)
            r['objective_sha256']=current['objective_sha256']
        r['scope_sha256']=records[i]['seal']
    return result


def evaluate(root,series,authority,demo=False):
    tasks,scenes,matrix,sources=series
    scope='demo' if demo else SCOPE
    require((demo and all(re.fullmatch(r'DEMO[0-9]+',t['a_id']) for t in tasks)) or
            (not demo and root==RECORDS and {t['a_id'] for t in tasks}==IDS),'scope or store')
    require(authority.get('scope',scope)==scope,'incorrect authority scope')
    result,tech=gate.inspect(root,tasks,scenes,matrix,sources,authority,scope=scope)
    require(result['scope']==scope and result['independent']['score_sha256']==fingerprint(result['scores']),
            'independent verification failed')
    result=certify_handoffs(root,authority,result,tech)
    result['platform_sha256']=platform()['platform_sha256']
    result['version_base']=BASE if not demo else 'demo'
    result['authority_sha256']=fingerprint(authority) if any(authority.get(k) for k in
                                       ['usage','decisions','handoffs','revoked']) else None
    result['gaps']=dict(Counter(k for row in result['rows'] for k in row['findings']))
    return result


def scan(authority=None,pin=None,init=False):
    if authority is not None:
        p=authority.absolute()
        require(p.resolve()==p and STORE not in p.parents and p.is_file(),'separate authorized source required')
    auth=gate.trust(authority,pin,RECORDS)
    report=evaluate(RECORDS,inputs(RECORDS,init),auth)
    require(report['index_sha256']==load(V4/'summary.json')['private_index_set'],'unverified index set')
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--init',action='store_true',help='copy verified archive indexes into the separate macOS store')
    parser.add_argument('--authority',type=Path)
    parser.add_argument('--authority-sha256')
    parser.add_argument('--id',choices=sorted(IDS))
    parser.add_argument('--out',type=Path,help='write a new file inside the controlled macOS directory')
    args=parser.parse_args()
    data=scan(args.authority,args.authority_sha256,args.init)
    if args.out:
        p=args.out.absolute()
        require(p==p.resolve() and PRIVATE in p.parents and RECORDS not in p.parents,'use evaluator storage')
        with p.open('xb') as stream:
            stream.write(encoded(data))
    sys.stdout.buffer.write(encoded(keyed(data['rows'])[args.id] if args.id else
                                    dict(summary=data['summary'],gaps=data['gaps'])))
