"""Isolate a transitive version change against both packaged lock files. Never edit the primary pair."""
import argparse
from pathlib import Path
import subprocess
import tarfile
import tempfile

from catalog import (HERE,HOST,PRIVATE,archives,compare,encoded,endpoints,fingerprint,load,
                     probe,require,sha,table)
from normal import OUT,collect,run_arm
from observations import inspect,summary
from projects import CACHE,WORK,extract,environment,check_graph,tomllib

PINS=PRIVATE/'adjusted'
CASE='A-069'
NAME='salsa-macro-rules'


def prepare(t,side,p,h,fetch):
    main=WORK/CASE/side
    primary=load(main/'result.json')
    dest=PINS/CASE/side
    dest.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp).resolve()
        tree=extract(p,h,root/'subject')
        require(fingerprint(tree)==primary['tree'],'changed subject')
        supplied=(root/'subject/Cargo.lock').read_bytes()
        pin,=[a for a in tomllib.loads(supplied.decode())['package'] if a['name']==NAME]
        version=pin['version']
        require(version in ('0.28.4','0.28.5') and version==t['version' if side=='old' else 'reference_endpoint'],
                'wrong published macro version')
        f,=(CACHE/'registry/cache').glob('index.crates.io-*')
        package=f/(NAME+'-'+version+'.crate')
        if not package.is_file() and fetch:
            b=subprocess.check_output(['curl','--proto','=https','-fsS','--retry','6','--retry-all-errors',
                                      '--max-time','50','--max-filesize','50000000',
                                      'https://static.crates.io/crates/'+NAME+'/'+package.name],timeout=350)
            require(sha(b)==pin['checksum'],'damaged package')
            package.write_bytes(b)
        require(package.resolve()==package and sha(package.read_bytes())==pin['checksum'],'wrong source bytes')
        d=root/'client'
        (d/'src').mkdir(parents=True)
        (d/'src/main.rs').write_text('fn main() {}\n')
        for k in ['Cargo.toml','Cargo.lock']:(d/k).write_bytes((main/k).read_bytes())
        def cargo(args):
            return subprocess.check_output(['cargo',*args,'--offline'],cwd=d,env=environment(root),timeout=90)
        cargo(['update','-p',NAME,'--precise',version])
        graph,features=check_graph(t,side,root,__import__('json').loads(cargo(
                ['metadata','--format-version','1','--filter-platform',HOST,'--locked'])))
        chosen=cargo(['tree','--target',HOST,'--edges','normal,build','--locked','--prefix','none','--format','{p}'])
        require((NAME+' v'+version) in chosen.decode() and features==primary['active'],'inactive or different features')
        def rest(path):
            return sorted((p['name'],p['version'],p.get('checksum')) for p in
                          tomllib.loads((path/'Cargo.lock').read_text())['package'] if p['name']!=NAME)
        require(rest(main)==rest(d),'other dependency drift')
        lock=(d/'Cargo.lock').read_bytes()
        rec=dict(primary,locked=sha(lock),graph=fingerprint(graph),packaged=sha(supplied),
                 selected=pin['checksum'],version=version,online_retry=False)
        for k,b in [('result.json',encoded(rec)),('Cargo.toml',(d/'Cargo.toml').read_bytes()),
                    ('graph.json',encoded(graph)),('Cargo.lock',lock)]:
            file=dest/k
            if file.exists():require(file.read_bytes()==b,'different capture')
            else:file.write_bytes(b)
        return rec


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--run',choices=['a','b'])
    ap.add_argument('--fetch',action='store_true')
    ap.add_argument('--create',action='store_true')
    o=ap.parse_args()
    require(probe()==load(HERE/'environment.json'),'environment drift')
    t=endpoints()[CASE]
    rows=[]
    for side,p,h in archives(t):
        cfg=prepare(t,side,p,h,o.fetch)
        if o.run:
            result=run_arm(t,side,p,h,OUT/('macro32'+o.run),PINS/CASE/side,collect(CASE))
            print(side,[(r['check']['code'],r.get('miri',{}).get('code')) for r in result['attempts'].values()],flush=True)
        else:
            for s in ['a','b']:
                for r in inspect(CASE,'macro32'+s,side,load(HERE/'baseline.json')['environment'],PINS):
                    rows.append(dict(r,package_lock_sha256=cfg['packaged'],actual_lock_sha256=cfg['locked'],
                                     selected_version=cfg['version'],selected_sha256=cfg['selected']))
    if rows:
        print(summary(rows))
        compare({HERE/'batches/P5.32/macro.csv':table(rows)},o.create)
