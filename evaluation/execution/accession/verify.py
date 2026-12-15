"""Check the admission snapshot. All build commands are confined to the two offline text parsers."""
import argparse,subprocess,tempfile,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from register import HERE,EX,OUT,require,initial_checks

def run(args,label):
    p=subprocess.run(args,cwd=EX,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=1800)
    if p.returncode:
        sys.stderr.buffer.write(p.stdout[-180:]+p.stderr[-1900:])
        raise ValueError('verification failed '+label)
    print('verified',label,flush=True)

def check(private=False,methods=None,downloads=None,include_history=True,final=True):
    initial_checks()
    controlled=['--private']if private else []
    if private:require(methods and methods.is_dir(),'methods path required')
    if include_history:
        old=[sys.executable,'-B',OUT/'verify.py',*controlled]
        if private:old+=['--methods',methods]
        if private and downloads:old+=['--downloads',downloads]
        run(old,'P5.25 through P5.48')
    def call(name,*args):
        run([sys.executable,'-B',HERE/(name+'.py'),*args],name+(' '+str(args[-1])if '--phase'in args else ''))
    call('admission_inputs',*controlled)
    call('compile_bridge',*controlled)
    for n in range(51,58):
        for script in ('release_compare','obligations'):call(script,*controlled,'--phase',str(n))
    for name in ('history_integrity','project_paths','project_pairs','root_names','candidate_scope','behavior_review',
                 'origin_links','status','tree_evidence'):
        call(name,*controlled)
    if private:
        with tempfile.TemporaryDirectory()as d:
            args=[]
            for manifest,tool,flag in [(OUT/'lexical','review_tokens','--tool'),
                                       (HERE/'legacy_syntax','review_legacy_syntax','--legacy')]:
                dest=Path(d).resolve()/tool
                for act in ('test','build'):
                    run(['cargo','+nightly',act,'--locked','--offline','--manifest-path',manifest/'Cargo.toml',
                         '--target-dir',dest],tool+' '+act)
                args.extend([flag,dest/'debug'/tool])
            call('review_masks',*args[:2])
            call('supplemental_views',*args)
            for test in ['test_masks','test_extensions']:call(test)
    else:
        call('review_masks')
        call('supplemental_views')
    call('method_links',*(['--methods',methods]if private else []))
    for name in ['worklists','transitions']:call(name,*controlled)
    for name in ('test_records','test_tree_evidence','test_transitions'):call(name)
    if final:
        call('closing',*controlled)
        call('historic_roles',*(['--methods',methods]if private else []))
        call('test_roles')
        call('capacity',*controlled)
        call('test_capacity')
    print('verified admission record',('controlled'if private else 'public'),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--private',action='store_true')
    p.add_argument('--methods',type=Path)
    p.add_argument('--downloads',type=Path)
    a=p.parse_args()
    require(a.private or not (a.methods or a.downloads),'controlled options require --private')
    check(a.private,a.methods.resolve()if a.methods else None,a.downloads.resolve()if a.downloads else None)
