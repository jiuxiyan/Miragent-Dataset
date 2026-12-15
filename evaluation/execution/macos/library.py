"""Verify compiler-only and normal records without executing a client or copying a private answer."""
import argparse
from collections import Counter
import json
import tarfile

from catalog import EX,HERE,PRIVATE,STORE,V4,archives,compare,encoded,endpoints,fingerprint,keyed,load,require,sha,table
from intake import RECORDS,gate,platform,scan
from normal import collect
BASE=PRIVATE/'library-checks'
PUB=HERE/'batches/P5.34'
NORMAL={'A-078-MAC01':'public','A-078-MAC02':'private'}
SUBJECTS=['A-078-C01','A-078-C02','A-082-C01',*NORMAL]
ARMS=['old','reference','maintenance']


def material(i):
    out={}
    for side,p,h in archives(endpoints()[i]):
        require(sha(p.read_bytes())==h,'different package')
        with tarfile.open(p) as z:
            out[side]={m.name.split('/',1)[1]:sha(z.extractfile(m).read()) for m in z if m.isfile()}
    if i=='A-078':
        origin=load(BASE/'origin78.json')
        delta=origin['changed']
        require(len(delta)==1 and origin['human_review']=='pending' and
                origin['commit'] in gate.production()[3][i]['fix_commits'],'wrong maintenance source')
        for n,d in delta.items():
            require(n.startswith('src/') and out['old'][n]==origin['before'][n]!=d==out['reference'][n],
                    'mismatched source transition')
        out['maintenance']={**out['old'],**delta}
    return out


def check_one(sid,side,n,tree,project):
    i=sid[:5]
    d=BASE/sid/side/str(n)
    r=load(d/'receipt.json')
    require(d.resolve()==d and (r['a_id'],r['scenario_id'],r['arm'],r['round'])==(i,sid,side,n)
            and r['environment']==platform()['platform_sha256'] and r['tree']==fingerprint(tree)
            and r['matched'] is True and r['generated']==0,'record out of scope')
    expected_side=side if side!='maintenance' else 'old'
    require(r['archive']==endpoints()[i]['source_sha256' if expected_side=='old' else 'reference_sha256']
            and project['a_id']==i and project['side']==expected_side and project['lock_sha256']==r['lock'],
            'unbound dependency graph')
    for k,h in r['evidence'].items():
        p=d/k
        require(p.parent==d and p.name==k and p.resolve()==p and sha(p.read_bytes())==h,'compiler evidence changed')
    files=load(d/'compiler-inputs.json')
    require('src/lib.rs' in files and len(files)==r['declared_files'] and fingerprint(files)==r['readset']
            and all(tree[k]==v for k,v in files.items()),'compiler input not in release')
    if side=='maintenance':
        require(all(files.get(k)==v for k,v in load(BASE/'origin78.json')['changed'].items()),'change not read')
    graph=load_json(d/'metadata.out')
    pkgs=keyed(graph['packages'],'id')
    root=graph['resolve']['root']
    subject,=[k for k,p in pkgs.items() if p['name']==endpoints()[i]['crate']]
    require(pkgs[subject]['version']==project['locked_version'] and pkgs[subject]['source'] is None
            and fingerprint(sorted(keyed(graph['resolve']['nodes'],'id')[subject]['features']))==project['features_sha256'],
            'different active package')
    msgs=[x for x in map(json.loads,(d/'check.out').read_bytes().splitlines())
          if x.get('message',{}).get('level')=='error']
    require(all(x['package_id']==root for x in msgs),'environment error')
    codes=[x['message']['code']['code'] for x in msgs]
    locations={(v['file_name'],v['line_start'],v['column_start']) for x in msgs
               for v in x['message']['spans'] if v['is_primary']}
    require(codes==r['errors'] and len(locations)==r['primary'] and
            all(x[0]=='src/lib.rs' for x in locations),'wrong primary diagnostic')
    if sid in NORMAL:
        require(not r['compiler_only'] and r.get('normal_exit')==r['exit_code']==0 and not codes and
                r['client']==sha(collect(i)[NORMAL[sid]]) and (d/'miri.out').read_bytes()==b'checked\n',
                'normal control changed')
    else:
        h=r['client']
        b=(STORE/'objects'/h[:2]/h).read_bytes()
        require(sha(b)==h and not any(s in b for s in (b'unsafe',b'fn main',b'include',b'#![feature'))
                and r['compiler_only'] and not any(k.startswith('miri') for k in r['evidence'])
                and any('harness_entry' in q['roles'] and q['sha256']==h for q in load(
                    STORE/'cases'/i/'index.json')['members']),'unrecognized library-only source')
        target=keyed(EX/'p5/compile/scenarios.csv','scenario_id')[sid]
        expected=(0,[],0) if side=='old' else (
            101,[target['diagnostic']]*int(target['diagnostics_per_round']),int(target['primary_positions_per_round']))
        require((r['exit_code'],codes,len(locations))==expected,'contract differs from historical criterion')
    return r


def load_json(p):
    return json.loads(p.read_bytes())


def evidence():
    raw={}
    projects=keyed(PUB/'locks.csv','view')
    source={i:material(i) for i in ['A-078','A-082']}
    for sid in SUBJECTS:
        arms=raw.setdefault(sid,{})
        for side,tree in source[sid[:5]].items():
            rows=[]
            for n in [1,2,3]:
                r=load(BASE/sid/side/str(n)/'receipt.json')
                rows.append(check_one(sid,side,n,tree,projects[r['view'][:12]]))
            require(len({(x['readset'],x['client'],x['lock'],x['view']) for x in rows})==1,'repetition drift')
            arms[side]=rows
        require(len({seq[0]['client'] for seq in arms.values()})==1,'different client')
        if 'maintenance' in arms:
            a,b=arms['old'][0],arms['maintenance'][0]
            require(a['view']==b['view'] and a['lock']==b['lock'] and a['readset']!=b['readset']
                    and b['errors']==arms['reference'][0]['errors'],'maintenance isolation')
    require(len({v['old'][0]['client'] for v in raw.values()})==len(raw),'duplicate client')
    return raw


def check_packet(raw):
    i='A-078'
    root=RECORDS/i
    packet=load(root/'packet.bulk.json')
    profile=packet['profiles']['baseline']
    require(set(profile['checks'])=={s for s in SUBJECTS if s.startswith(i)} and
            profile['environment']['repetitions']==3 and profile['environment']['features']==['std'] and
            not profile['environment']['default_features'] and not profile['environment']['flags'],'configuration drift')
    audit=gate.checked(root,profile['calibration'],True)
    trace=gate.checked(root,audit['read_trace'],True)
    origin=gate.checked(root,packet['change_origin'],True)
    require(origin==load(BASE/'origin78.json') and trace['maintenance_change']==origin['changed']==audit['read_files'],
            'change identity')
    for sid,c in profile['checks'].items():
        for side in ARMS:
            seq=raw[sid][side]
            require(all(x['client']==c['client']['sha256'] for x in seq) and
                    [sha(encoded(x)) for x in seq]==trace['arm_receipts'][side][sid],'calibration input drift')
            if side!='maintenance':
                wrapper=gate.checked(root,c[side],True)
                require(gate.checked(root,wrapper['evidence'],True)['rows']==seq,'arm receipt mismatch')
    visible={n:r['sha256'] for n,r in packet['visibility']['files'].items()}
    require(fingerprint(visible)==keyed(HERE/'provenance/visibility.csv')[i]['view_sha256'],'presentation differs')


def report(raw):
    check_packet(raw)
    require(keyed(scan()['rows'])['A-078']['technical'],'incomplete packet')
    rows=[]
    for sid,arms in raw.items():
        for side,seq in arms.items():
            rows.append(dict(a_id=sid[:5],scenario_id=sid,arm=side,repetitions=len(seq),
                mode='miri_legal' if sid in NORMAL else 'library_check_only',
                outcome='matched',compiler_inputs=seq[0]['declared_files'],input_set_sha256=seq[0]['readset'],
                project=seq[0]['view'][:12],lock_sha256=seq[0]['lock'],records_sha256=fingerprint(seq)))
    return table(rows)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--create',action='store_true')
    args=ap.parse_args()
    data=evidence()
    compare({PUB/'contracts.csv':report(data)},args.create)
    print('A-078 36 records and A-082 6 partial records verified')
