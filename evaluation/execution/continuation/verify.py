"""Recompute this cut. Default reads only versioned artifacts. No benchmark clients are launched."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import *
import argparse, subprocess, tempfile

def run(cmd,label):
    p=subprocess.run(cmd,cwd=EX,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=1200)
    if p.returncode:
        sys.stderr.buffer.write(p.stdout[-180:]+p.stderr[-2400:])
        raise ValueError('failed '+label)
    print('verified',label,flush=True)

def py(name,*args):
    label=Path(name).name
    if '--phase'in args:label+=' '+str(args[args.index('--phase')+1])
    if '--prepare'in args:label+=' dependency graphs'
    run([sys.executable,'-B',name,*args],label)

def check(private=False,methods=None,downloads=None):
    root_check()
    opt=['--private'] if private else []
    py(MAC/'verify.py',*opt)
    def script(name,*a):py(OUT/(name+'.py'),*a)
    if private:
        require(methods and methods.is_dir(),'method directories required')
        py(MAC/'usage.py','--methods',methods,'--old-records',PRIVATE/'pre-macos')
    script('usage_delta',*(['--methods',methods] if private else []))
    for name in ['first_review','receipts']:script(name,*opt)
    for phase in (41,42,43):
        script('change_links','--phase',str(phase),*opt)
        if phase!=43:script('priority_runtime','--phase',str(phase),*opt)
        if phase==42:script('boundaries',*opt)
    script('direct_reads',*opt)
    with tempfile.TemporaryDirectory() as td:
        params=[]
        if private:
            for action in ('test','build'):
                run(['cargo','+nightly',action,'--locked','--offline','--manifest-path',
                     OUT/'lexical/Cargo.toml','--target-dir',td],'lexical '+action)
            params=['--tool',Path(td).resolve()/'debug/review_tokens']
        for name in ['projections','review_recheck']:script(name,*params)
    for name in ['profile_cases','unbound','project_map']:script(name,*opt)
    if private:script('linked_checks','--private','--prepare')
    for name in ['linked_checks','observer_output','historical_graphs','disputes','dependency_hints',
                 'build_scope','benign','differences']:script(name,*opt)
    script('archive_followup',*opt,*(['--downloads',downloads]if downloads else []))
    script('test_rolling')
    if private:
        from rolling import archived
        archived(False)
        print('verified live double build against the archived cut',flush=True)
    script('final_status')
    script('test_status')
    script('localized')
    script('visibility_scope',*opt)
    print('checked P5.39-P5.48',('controlled' if private else 'public'),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--private',action='store_true')
    p.add_argument('--methods',type=Path)
    p.add_argument('--downloads',type=Path)
    a=p.parse_args()
    require(a.private==bool(a.methods)and(not a.downloads or a.private),'controlled inputs require --private and --methods')
    check(a.private,a.methods,a.downloads)
