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
NORMAL.update({'A-082-MAC01':'public','A-082-MAC02':'private'})
LATE=['A-082-C01','A-082-C02','A-082-MAC01','A-082-MAC02']


def origin_path(i):
    require(i in ('A-078','A-082'),'unsupported source')
    return BASE/('origin'+i[-2:]+'.json')


def eligible_library(b):
    from visibility import PARSER,policy
    import re
    node=PARSER.parse(b).root_node
    if node.has_error or re.search(rb'fn\s+main|include|extern\s+"|#!\[feature|asm!|env!|std::(fs|net|process)',b):
        return False
    pending=[node]
    while pending:
        n=pending.pop()
        if n.type in ('line_comment','block_comment'):continue
        if n.type=='unsafe' or (not n.child_count and b'unsafe' in n.text):return False
        pending.extend(n.children)
    return not re.search(r'\bunsafe\b',policy.mask(b.decode())) and set(
        re.findall(rb'(\w+)!\s*[({]',b))<={b'unreachable'}

ARMS=['old','reference','maintenance']


def material(i,late=False):
    out={}
    for side,p,h in archives(endpoints()[i]):
        require(sha(p.read_bytes())==h,'different package')
        with tarfile.open(p) as z:
            out[side]={m.name.split('/',1)[1]:sha(z.extractfile(m).read()) for m in z if m.isfile()}
    if i=='A-078' or late:
        origin=load(origin_path(i))
        delta=origin['changed']
        require(len(delta)==1 and origin['human_review']=='pending' and
                origin['commit'] in gate.production()[3][i]['fix_commits'],'wrong maintenance source')
        for n,d in delta.items():
            require(n.startswith('src/') and out['old'][n]==origin['before'][n]!=d,'wrong maintenance parent')
            if i=='A-078':require(d==out['reference'][n],'different verified release bytes')
            else:
                from hashlib import sha1
                b=(BASE/'maintenance82.bin').read_bytes()
                key=sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
                require(key==origin['upstream_blob'] and sha(b)==d and
                        d!=origin['later_release'][n]==out['reference'][n],'wrong registered source')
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
        require(all(files.get(k)==v for k,v in load(origin_path(i))['changed'].items()),'change not read')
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
        require(sha(b)==h and eligible_library(b)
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


def evidence(late=False):
    raw={}
    projects=keyed(PUB/'locks.csv','view')
    source={i:material(i,late) for i in (['A-082'] if late else ['A-078','A-082'])}
    for sid in (LATE if late else SUBJECTS):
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


def type_signature(sid):
    records=set()
    for arm in ('reference','maintenance'):
        for n in (1,2,3):
            raw=(BASE/sid/arm/str(n)/'check.out').read_bytes()
            errors=[r['message'] for r in map(json.loads,raw.splitlines())
                    if r.get('message',{}).get('level')=='error']
            # Bind message, diagnostic code and every primary span, preserving repetitions.
            sites=sorted((e['code']['code'],s['line_start'],s['column_start'],s['line_end'],s['column_end'],
                          sha(e['message'].encode())) for e in errors for s in e['spans'] if s['is_primary'])
            require(sites and len(sites)==len(errors),'diagnostic multiplicity changed')
            records.add(fingerprint(sites))
    require(len(records)==1,'unexpected diagnostic difference')
    return records.pop()


def check_packet(raw,i='A-078'):
    root=RECORDS/i
    packet=load(root/'packet.bulk.json')
    profile=packet['profiles']['baseline']
    require(set(profile['checks'])=={s for s in raw if s.startswith(i)} and
            profile['environment']['repetitions']==3 and profile['environment']['features']==['std'] and
            not profile['environment']['default_features'] and not profile['environment']['flags'],'configuration drift')
    audit=gate.checked(root,profile['calibration'],True)
    trace=gate.checked(root,audit['read_trace'],True)
    origin=gate.checked(root,packet['change_origin'],True)
    require(origin==load(origin_path(i)) and trace['maintenance_change']==origin['changed']==audit['read_files'],
            'change identity')
    if i=='A-082':
        sigs={s:type_signature(s) for s in ('A-082-C01','A-082-C02')}
        require(len(set(sigs.values()))==2 and all(profile['checks'][s]['rule'].endswith(h)
                for s,h in sigs.items()),'mismatched type signature')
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


def report(raw,i='A-078'):
    check_packet(raw,i)
    require(keyed(scan()['rows'])[i]['technical'],'incomplete packet')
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
    ap.add_argument('--late',action='store_true')
    args=ap.parse_args()
    data=evidence(args.late)
    folder=HERE/'batches/P5.36' if args.late else PUB
    compare({folder/'contracts.csv':report(data,'A-082' if args.late else 'A-078')},args.create)
    print('A-082 36 records verified' if args.late else 'A-078 36 records and A-082 6 partial records verified')
