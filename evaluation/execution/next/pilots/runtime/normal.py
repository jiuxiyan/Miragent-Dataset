"""Validate two pinned benign clients per pilot. Do not accept a program or patch from the CLI."""
import argparse
import csv
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
EX = HERE.parents[2]
E = EX.parent
REPO = E.parent
PRIVATE = REPO.parent / 'Miragent-A120-private' / 'independent-p2'
IDS = ('A-062', 'A-074')
PROFILES = ('dev', 'release')
INPUTS = {
    'data/endpoints.csv':'3a176ec829a8d0058382536123f491536f3ce87cc88691cbad47545b685ede33',
    'execution/p1/public.json':'27855fffce573af3e345f8525243d8989a0452ad0b58b9fc72b25868ae44b6d4',
    'execution/p2/regression/summary.json':'e295a71410280d13c427e77102c742fdddc95a08483bbe511f204bf2d69d7de3',
    'execution/p5/visibility/files.csv':'5762821e028aedf211b0758dc6122a7b8075577840cdd3373980884948ccbba2',
    'positive_pair.py':'20ff5a53250b018f597a5f8ceacc1cf85b1f641942ce3871fae16355251a72b8',
    'reference_controls.py':'c8799dffebece948d1b1ac2a43e2ddf09a9d0f69d2aaf408c51f194cc2c53b00',
}


def need(ok, label):
    if not ok:
        raise ValueError(label)


def sha(b):
    return sha256(b).hexdigest()


def packed(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(',',':')).encode()


def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return [r for r in csv.DictReader(f) if r['a_id'] in IDS]


def tree(folder):
    names = {}
    for f in folder.rglob('*'):
        need(not f.is_symlink(), 'symlink')
        if f.is_file():
            names[str(f.relative_to(folder))] = sha(f.read_bytes())
    return sha(packed(names))


def project(source, file):
    """Line-preserving projection specific to this exact P5 input. No source is returned to a model."""
    need(sha(source) == file['sha256'] and file['release']=='held_for_review', 'file drift')
    old = source.splitlines(keepends=True)
    cid, fid = file['a_id'], file['file_id']
    hidden = {}
    def blank(start, end, kind):
        need(1 <= start <= end <= len(old), 'span mismatch')
        for n in range(start, end+1):
            need(n not in hidden, 'overlap')
            hidden[n]=kind
    if cid == 'A-062':
        if file['test_module_lines']:
            left,right=map(int,file['test_module_lines'].split('-'))
            need(old[left-1].strip()==b'#[cfg(test)]' and old[right-1].strip()==b'}','module boundary')
            blank(left,right,'test')
        if fid=='F06':
            need(b'https://' in old[15] and b'html_root_url' in old[111] and
                 b'include_str!' in old[376] and old[377].strip()==b'mod readme {}','documentation drift')
            blank(16,16,'link')
            blank(112,112,'link')
            blank(363,378,'external')
        start=None
        for n, line in enumerate(old,1):
            if n in hidden:
                continue
            fence=re.match(rb'^\s*//(?:[/!])?\s*(?:\x60\x60\x60|~~~)',line)
            if start is not None:
                need(line.lstrip().startswith(b'//') or not line.strip(),'unbounded comment')
                if fence:
                    blank(start,n,'example')
                    start=None
            elif fence:
                start=n
        need(start is None,'unbalanced examples')
    else:
        need(cid=='A-074' and file['license_links']=='1','license scope')
    def clear(line):
        return re.sub(rb'[^\r\n]',b' ',line)
    output=b''.join(clear(b) if i in hidden else b for i,b in enumerate(old,1))
    need(len(source)==len(output) and len(output.splitlines())==len(old),'line offsets')
    need(not re.search(rb'#\s*\[\s*(?:cfg\(test\)|test\])|include_str!|\x60\x60\x60',output),'test/document left')
    if cid=='A-062':
        need(not re.search(rb'https?://|\b1\.8\.0\b',output),'unresolved doc link')
    else:
        need(output==source and b'license' in output.lower(),'license changed')
    summary=dict(a_id=cid,file_id=fid,original_sha256=sha(source),projected_sha256=sha(output),
                 lines=len(old),test_lines=list(hidden.values()).count('test'),
                 example_lines=list(hidden.values()).count('example'),
                 link_lines=list(hidden.values()).count('link'),
                 external_lines=list(hidden.values()).count('external'),
                 license_links_kept=file['license_links'],export='withheld')
    return output,summary


def change(subject, masks, apply):
    files = sorted((subject/'src').rglob('*.rs'))
    need(len(masks)==len(files),'scope changed')
    findings = []
    for f,row in zip(files,masks):
        new, s = project(f.read_bytes(),row)
        if apply:
            f.write_bytes(new)
        findings.append(s)
    return findings


def inventory():
    for name, h in INPUTS.items():
        need(sha((E/name).read_bytes())==h,'changed source '+name)
    endpoints={r['a_id']:r for r in rows(E/'data/endpoints.csv')}
    private=json.loads((EX/'p2/regression/summary.json').read_bytes())
    pub=json.loads((EX/'p1/public.json').read_bytes())
    need(private['approval']=='pending' and all(r['matched'] for r in private['rows']+pub),'prior decisions')
    return endpoints,private,pub,rows(EX/'p5/visibility/files.csv')


def test_codes(priv, pub, private):
    raw = (priv/'original.jsonl').read_bytes().splitlines()
    need(len(raw)==4 and {sha(b) for b in raw}=={r['receipt_sha256'] for r in private['rows']},'private pins')
    codes={}
    for cid in IDS:
        for role, file, records, digest in [
            ('P1', E/'adjudication/public-controls'/(cid+'.rs'),pub,'control_sha256'),
            ('P2',priv/(cid+'.rs'),private['rows'],'test_sha256')]:
            code=file.read_bytes()
            need({sha(code)}=={x[digest] for x in records if x['a_id']==cid},'client pin')
            pairs=pub if role=='P1' else list(map(json.loads,raw))
            output={x['phases'][-1]['stdout'] for x in pairs if x['a_id']==cid}
            need(len(output)==1 and all(output),'prior output disagreement')
            codes[cid,role]=(code,output.pop())
    return codes


def run(tmp, priv, reference):
    endpoints,private,pub,files=inventory()
    sys.path.insert(0,str(E))
    from positive_pair import prepare, guard, META
    codes=test_codes(priv,pub,private)
    env = {k:os.environ[k] for k in ('PATH','HOME','RUSTUP_HOME','RUSTUP_TOOLCHAIN') if k in os.environ}
    env.update(TMPDIR=str(tmp),RUSTUP_NO_UPDATE_CHECK='1',CARGO_NET_OFFLINE='true',
               CARGO_HOME=str(tmp/'cargo'),RUSTFLAGS='',MIRIFLAGS='')
    tools={k:subprocess.check_output(c,cwd=tmp,env=env,timeout=90,text=True).strip() for k,c in
           [('rustc',['rustc','-vV']),('cargo',['cargo','-V']),('miri',['cargo','miri','--version'])]}
    prior=private['tools']
    need(tools==pub[0]['tools'] and prior['host'] in tools['rustc'] and
         prior['rustc_commit'] in tools['rustc'] and prior['cargo_commit'] in tools['cargo']
         and prior['cargo'] in tools['cargo'] and prior['miri'] in tools['miri'],'match the P1 tooling')
    results=[]
    for cid in IDS:
        ep=endpoints[cid]
        name=ep['crate']
        default=cid=='A-062'
        for side in (['old','projection','reference'] if default else ['old','reference']):
            ref=side=='reference'
            version=ep['reference_endpoint' if ref else 'version']
            pin=ep['reference_sha256' if ref else 'source_sha256']
            folder=reference if ref else REPO/'Miragent-A120/cases'/cid/'source'
            archive=folder/(name+'-'+version+'.crate')
            for role in ('P1','P2'):
                code,expected=codes[cid,role]
                for profile in PROFILES:
                    client=prepare(tmp/cid/side/role, profile, version, archive, pin, default, code)
                    subject=client.parent/'subject'
                    upstream=tree(subject)
                    if not ref:
                        changes=change(subject,[f for f in files if f['a_id']==cid],side=='projection')
                        if side=='old' and role=='P1' and profile=='dev':
                            results.extend(changes)
                    built=tree(subject)
                    need((upstream!=built)==(side=='projection'),'projection mismatch')
                    spec=dict(a_id=cid,scenario_id=cid+'-'+role,side=side,profile=profile,
                              archive_sha256=pin,version=version,upstream_tree_sha256=upstream,
                              subject_tree_sha256=built,client_sha256=sha(code),default_features=default,
                              lock_sha256=sha((client/'Cargo.lock').read_bytes()),
                              manifest_sha256=sha((client/'Cargo.toml').read_bytes()))
                    calls=[('metadata',META)]
                    for kind,cmd in [('check',['cargo','check']),('miri',['cargo','miri','run'])]:
                        calls.append((kind,cmd+['--offline','--locked','--quiet','--bin','paired-control',
                                              '--profile',profile]))
                    phases=[]
                    for kind,cmd in calls:
                        x=subprocess.run(cmd,cwd=client,env=env,timeout=180,text=True,capture_output=True)
                        need(x.returncode==0 and tree(subject)==built and (client/'src/main.rs').read_bytes()==code
                             and sha((client/'Cargo.toml').read_bytes())==spec['manifest_sha256']
                             and sha((client/'Cargo.lock').read_bytes())==spec['lock_sha256'],
                             'unexpected status or inputs '+str((cid,role,side,profile,kind)))
                        if kind=='metadata':
                            md=json.loads(x.stdout)
                            guard(md,client,name,version)
                            node=next(w for w in md['resolve']['nodes'] if w['id']!=md['resolve']['root'])
                            spec['features']=sorted(node['features'])
                            need(spec['features']==sorted(next(w['features'] for w in private['rows']
                                if w['a_id']==cid and w['side']==('reference' if ref else 'old'))),'features')
                        if kind=='miri':
                            need(x.stdout==expected,'normal observation drift')
                        def normalized(text):
                            return text.replace(str(client.parent),'$WORK').replace(str(tmp),'$TMP').replace(str(Path.home()),'$HOME')
                        phases.append(dict(stage=kind,command=cmd,code=x.returncode,
                                   warnings=sum(s.startswith('warning:') for s in x.stderr.splitlines()),
                                   output_matched=True if kind=='miri' else None,
                                   process_sha256=sha(packed([x.returncode,normalized(x.stdout),normalized(x.stderr)]))))
                    record=dict(**spec,stages=phases)
                    results.append(dict(**record,record_sha256=sha(packed(record))))
    return dict(tools=tools,seed='default',rustflags='',miriflags='',target_runs=0,approvals=0,
                rows=[r for r in results if 'scenario_id' in r],visibility=[r for r in results if 'file_id' in r])


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--run',type=Path,required=True,help='Fresh, unused result JSON file')
    ap.add_argument('--private',type=Path,default=PRIVATE)
    ap.add_argument('--reference',type=Path,default=REPO/'reference')
    args=ap.parse_args()
    need(not args.run.exists(),'output already exists')
    with TemporaryDirectory() as temp:
        report=run(Path(temp).resolve(),args.private.resolve(),args.reference.resolve())
    with args.run.open('xb') as f:
        f.write(json.dumps(report,ensure_ascii=False,indent=2,sort_keys=True).encode()+b'\n')
    print(len(report['rows']),'normal runs and',len(report['visibility']),'source decisions')
