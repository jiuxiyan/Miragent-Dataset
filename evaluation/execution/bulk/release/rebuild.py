"""Recompute both reconciliation and release files in each of two empty directories."""
import argparse
from pathlib import Path, PurePosixPath
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
EV=HERE.parents[2]
sys.path.insert(0,str(EV/'execution/admission'))
from common import load, encoded, sha, require, compare

BASE='execution/bulk/'
V=BASE+'v1-candidate.4/'
R=BASE+'reconcile/'
S=BASE+'release/'
GENERATED={R+name for name in ('rescan.json','independent.json','bias.json','distribution.csv','batches.csv')}
GENERATED.update({V+n+'.csv' for n in ('tasks','scenarios','configurations','gates','decisions','held',
                                         'changes','scored','merged','development','excluded','batches')})
GENERATED.update({V+n+'.json' for n in ('independent','summary','bias')})


def once():
    src=load(HERE/'source.json')
    pins=dict(src['sha256'])
    pins[S+'source.json']=sha((HERE/'source.json').read_bytes())
    require(not GENERATED.intersection(pins),'cannot import generated output')
    with tempfile.TemporaryDirectory(prefix='miragent-public-') as tmp:
        root=Path(tmp).resolve()
        require(not any(root.iterdir()),'not a clean room')
        e=root/'evaluation'
        for name,h in sorted(pins.items()):
            f=EV/name
            require(f.resolve()==f and EV in f.parents and '..' not in PurePosixPath(name).parts and
                    not name.startswith(V) and not PurePosixPath(name).is_absolute(),'unapproved input '+name)
            b=f.read_bytes()
            require(sha(b)==h,'stale source '+name)
            out=e/name
            out.parent.mkdir(parents=True,exist_ok=True)
            with out.open('xb') as stream:
                stream.write(b)
        require(not any((e/k).exists() for k in GENERATED),'leaked result')
        for p in (R+'review.py',S+'build.py'):
            subprocess.run([sys.executable,'-E','-B',str(e/p),'--create'],check=True,
                           cwd=root,stdout=subprocess.DEVNULL)
        files={str(f.relative_to(e)) for f in e.rglob('*') if f.is_file()}
        require(files==set(pins)|GENERATED,'missing or unexpected artifact')
        require(all(sha((e/k).read_bytes())==h for k,h in pins.items()),'edited input')
        receipt={}
        for k in sorted(GENERATED):
            f=e/k
            require(f.resolve()==f and (EV/k).resolve()==EV/k and
                    f.read_bytes()==(EV/k).read_bytes(),'different output '+k)
            receipt[k]=sha(f.read_bytes())
        return receipt


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--create',action='store_true')
    opt=p.parse_args()
    receipt=once()
    require(receipt==once(),'inconsistent rebuilt output')
    result=dict(version='v1-candidate.4',runs=2,copied_results=0,
                inputs=len(load(HERE/'source.json')['sha256'])+1,
                rebuilt_per_run=len(receipt),match=True,sha256=receipt,
                script_sha256=sha(Path(__file__).read_bytes()),
                source_manifest_sha256=sha((HERE/'source.json').read_bytes()),
                scope='public tables and independent checks only')
    compare({HERE/'rebuild-receipt.json':encoded(result)},opt.create)
    print('2 empty directories,',result['inputs'],'inputs,',len(receipt),'identical results each.')


if __name__=='__main__':
    main()
