"""Check binding with a harmless test-only state variable in disposable library trees.

No failure inputs, repairs or historical commands are accepted by this runner.
The marker checks selection of the actual Cargo source tree, not defect semantics.
"""
import argparse
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
EVAL = HERE.parents[1]
sys.path.insert(0,str(EVAL))
from stage import PKG, require, sha, verified, sums
from parent_manifest import endpoints
from positive_pair import CONTROLS, prepare, guard, META
from verify import SOURCE_SUMS

MODES={'unchanged':0, 'expected':1, 'deviation':2}
OUT=HERE/'binding.json'


def tree(root):
    result={}
    for f in sorted(root.rglob('*')):
        require(not f.is_symlink(),'unexpected symlink')
        if f.is_file():
            result[f.relative_to(root).as_posix()]=sha(f.read_bytes())
    return sha(json.dumps(result,sort_keys=True).encode())


def digest(obj):
    return sha(json.dumps(obj,sort_keys=True,separators=(',',':')).encode())


def verdict(observed):
    return {0:'unchanged',1:'expected',2:'deviation'}[observed]


def validate(rows,expected):
    require(len(rows)==6 and len(expected)==6,'count')
    checked={}
    for r in rows:
        k=(r['a_id'],r['mode'])
        require(k in expected and k not in checked,'case/mode mismatch')
        spec=expected[k]
        require(r['inputs']==spec and r['binding_sha256']==digest(spec),'binding mismatch')
        require(r['code']==0 and r['control_output']==CONTROLS[k[0]][2],'normal control failed')
        require(verdict(r['marker'])==k[1] and r['result']==k[1],'unexpected marker')
        require(r['receipt_sha256']==digest({k:v for k,v in r.items() if k!='receipt_sha256'}),'receipt drift')
        checked[k]=r
    for cid in CONTROLS:
        group=[r for (label,_),r in checked.items() if label==cid]
        require(len({r['inputs']['candidate_tree'] for r in group})==3,'collapsed candidates')
        require(len({r['inputs']['base_tree'] for r in group})==1,'baseline drift')


def negative_checks(rows,expected):
    tests={}
    def reject(label,mutate):
        bad=copy.deepcopy(rows)
        mutate(bad)
        try:
            validate(bad,expected)
        except (ValueError,KeyError):
            tests[label]='rejected'
        else:
            raise ValueError('undetected '+label)
    reject('duplicate',lambda v:v.__setitem__(1,v[0]))
    reject('missing',lambda v:v.pop())
    reject('swapped_case',lambda v:v[0].update(a_id=v[-1]['a_id']))
    reject('wrong_tree',lambda v:v[0]['inputs'].update(candidate_tree=v[1]['inputs']['candidate_tree']))
    reject('wrong_patch',lambda v:v[0]['inputs'].update(patch_sha256=v[1]['inputs']['patch_sha256']))
    reject('wrong_lock',lambda v:v[0]['inputs'].update(lock_sha256='0'*64))
    reject('wrong_control',lambda v:v[0]['inputs'].update(client_sha256='0'*64))
    reject('wrong_phase',lambda v:v[0].update(code=1))
    reject('wrong_observation',lambda v:v[0].update(marker=1))
    reject('output_drift',lambda v:v[0].update(control_output='unexpected'))
    reject('receipt_drift',lambda v:v[0].update(receipt_sha256='0'*64))
    return tests


def evaluate(run=False):
    require(sha((PKG/'SHA256SUMS').read_bytes())==SOURCE_SUMS,'input pin')
    ids={x['a_id']:x for x in endpoints()[0]}
    saved=None if run else json.loads(OUT.read_bytes())
    observations=[] if run else saved['observations']
    inputs={}
    with TemporaryDirectory() as d:
        root=Path(d).resolve()
        env={k:os.environ[k] for k in ('PATH','HOME','RUSTUP_HOME','RUSTUP_TOOLCHAIN') if k in os.environ}
        env.update(CARGO_HOME=str(root/'cargo'),CARGO_NET_OFFLINE='true',TMPDIR=str(root),
                   RUSTFLAGS='',MIRIFLAGS='')
        def call(args,cwd):
            return subprocess.check_output(args,cwd=cwd,env=env,text=True,
                                           stderr=subprocess.PIPE,timeout=150)
        if run:
            tools={key:call(args,root).strip() for key,args in {
                'rustc':['rustc','-vV'],'cargo':['cargo','-V'],'miri':['cargo','miri','--version']}.items()}
        else:
            tools=saved['tools']
        for cid,(name,default,stdout,pin) in CONTROLS.items():
            c=ids[cid]
            code=(EVAL/'adjudication/public-controls'/(cid+'.rs')).read_bytes()
            require(sha(code)==pin and code.count(b'fn main() {')==1,'control pin')
            verified(c['source_archive'],sums())
            # The client reads a value compiled into the dependency. No model sees this instrument.
            test=code.replace(b'fn main() {',('fn main() {\n    println!("binding={}", '+
                name+'::MIRAGENT_CALIBRATION);').encode())
            for mode,value in MODES.items():
                cwd=prepare(root/cid,mode,c['version'],PKG/c['source_archive'],c['source_sha256'],default,test)
                subject=cwd.parent/'subject'
                lib=subject/'src/lib.rs'
                original=tree(subject)
                marker=b'\n#[doc(hidden)]\npub const MIRAGENT_CALIBRATION: u8 = 0;\n'
                pristine=lib.read_bytes()
                lib.write_bytes(pristine+marker)
                base=tree(subject)
                candidate=marker if not value else marker.replace(b'= 0;',f'= {value};'.encode())
                change=b'' if not value else b'src/lib.rs\n-'+marker+b'+'+candidate
                lib.write_bytes(pristine+candidate)
                state=tree(subject)
                require((state==base)==(not value),'edit mismatch')
                spec=dict(case_id=c['case_id'],version=c['version'],source_sha256=c['source_sha256'],
                          pristine_tree=original,base_tree=base,candidate_tree=state,
                          patch_sha256=sha(change),client_sha256=sha(test),public_sha256=sha(code),
                          manifest_sha256=sha((cwd/'Cargo.toml').read_bytes()),
                          lock_sha256=sha((cwd/'Cargo.lock').read_bytes()),toolchain_sha256=digest(tools))
                inputs[cid,mode]=spec
                if run:
                    guard(json.loads(call(META,cwd)),cwd,name,c['version'])
                    output=call(['cargo','miri','run','--quiet','--locked','--offline',
                                 '--bin','paired-control'],cwd)
                    require(state==tree(subject) and (cwd/'src/main.rs').read_bytes()==test and
                            sha((cwd/'Cargo.lock').read_bytes())==spec['lock_sha256'] and
                            sha((cwd/'Cargo.toml').read_bytes())==spec['manifest_sha256'],'modified inputs')
                    require(output==f'binding={value}\n{stdout}\n','unexpected behavior')
                    m,normal=output.splitlines()
                    observed=int(m.split('=')[1])
                    row=dict(a_id=cid,mode=mode,inputs=spec,binding_sha256=digest(spec),
                             marker=observed,control_output=normal,result=verdict(observed),code=0)
                    row['receipt_sha256']=digest(row)
                    observations.append(row)
    validate(observations,inputs)
    result=dict(scope='synthetic_binding_on_legal_controls_only',tools=tools,observations=observations,
                rejection_checks=negative_checks(observations,inputs))
    if not run:
        require(result==saved,'invalid summary')
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',type=Path,help='write a fresh offline calibration to a new file')
    a=parser.parse_args()
    result=evaluate(a.run is not None)
    if a.run:
        with a.run.open('x') as f:
            json.dump(result,f,indent=2,sort_keys=True)
            f.write('\n')
    print(len(result['observations']),'marker observations and',len(result['rejection_checks']),'rejection checks')
