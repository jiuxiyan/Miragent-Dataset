"""P5.25. Verify a pinned macOS profile and map the historical catalog without granting credit."""
import argparse
from collections import Counter, defaultdict
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
EX = HERE.parent
EV = EX.parent
ROOT = EV.parent
STORE = ROOT.parent / 'Miragent-A120-private'
PRIVATE = STORE / 'macos'
V4 = EX / 'bulk/v1-candidate.4'
SCOPE = 'a120-macos-1'
BASE = '6826485963a96777d9848b94bc05deb2680b1b4e'
HOST = 'aarch64-apple-darwin'
sys.path.insert(0, str(EX / 'admission'))
from common import (IDS, SIX, compare, encoded, fingerprint, keyed, load, require,
                    sha, table, unique_json)


def command(*args):
    return subprocess.check_output(args, text=True, timeout=90).strip()


def probe():
    require(command('uname', '-s') == 'Darwin' and command('uname', '-m') == 'arm64',
            'this profile requires native Apple Silicon')
    binaries = {}
    for tool in ('rustc','cargo','miri','cargo-miri','rustdoc'):
        path = Path(command('rustup','which','--toolchain','nightly',tool))
        binaries[tool] = sha(path.read_bytes())
    rustc = command('rustc','+nightly','-Vv')
    cargo = command('cargo','+nightly','-Vv')
    require(('host: '+HOST) in rustc and ('host: '+HOST) in cargo, 'wrong target')
    return dict(scope=SCOPE, host=HOST, os=command('sw_vers','-productVersion'),
                os_build=command('sw_vers','-buildVersion'),sdk=command('xcrun','--show-sdk-version'),
                sdk_build=command('xcrun','--show-sdk-build-version'),
                clang=command('xcrun','clang','--version').splitlines()[0],
                cargo=cargo.splitlines()[:5],rustc=rustc.splitlines(),
                miri=command('cargo','+nightly','miri','--version'), binaries=binaries)


def smoke():
    # Only this self-contained standard library example runs here.
    with tempfile.TemporaryDirectory() as folder:
        root=Path(folder).resolve()
        (root/'src').mkdir()
        (root/'Cargo.toml').write_text('[package]\nname="env_probe"\nversion="0.0.0"\nedition="2021"\n[workspace]\n')
        code='fn main(){let x=vec![3u16,5,8];assert_eq!(x.iter().sum::<u16>(),16);println!("ok");}\n'
        (root/'src/main.rs').write_text(code)
        env={k:v for k,v in os.environ.items() if k in ('HOME','PATH','RUSTUP_HOME')}
        env.update(CARGO_HOME=str(root/'cargo'),CARGO_NET_OFFLINE='true',TMPDIR=str(root),
                   RUSTUP_TOOLCHAIN='nightly',RUSTFLAGS='',MIRIFLAGS='')
        checks=[]
        for release in (False,True):
            for phase in (['check'],['miri','run']):
                flags=['--release'] if release else []
                cmd=['cargo',*phase,'--offline','--quiet',*flags]
                result=subprocess.run(cmd,env=env,cwd=root,capture_output=True,check=True,timeout=240)
                require(result.stdout==(b'ok\n' if phase[0]=='miri' else b''),'unexpected probe result')
                checks.append(dict(phase=phase[0],profile='release' if release else 'dev',
                                   exit_code=result.returncode,stdout_sha256=sha(result.stdout)))
        return dict(source_sha256=sha(code.encode()),dataset_runs=0,checks=checks)


def queue():
    return keyed(EX/'P5-MACOS-QUEUE.csv',ids=IDS)


def archives(t):
    name=t['crate']
    old=f"{name}-{t['version']}.crate"
    ref=f"{name}-{t['reference_endpoint']}.crate"
    return [('old', ROOT/'Miragent-A120/cases'/t['a_id']/'source'/old,t['source_sha256']),
            ('reference',ROOT/'reference'/ref,t['reference_sha256'])]


def endpoints(private=False):
    tasks=keyed(V4/'tasks.csv',ids=IDS)
    ends=keyed(EV/'data/endpoints.csv',ids=IDS)
    for i,t in tasks.items():
        require(all(t[k]==ends[i][k] for k in ('case_id','crate','version','source_sha256',
                  'reference_endpoint','reference_sha256')), 'endpoint mismatch '+i)
        if private:
            ix=load(STORE/'cases'/i/'index.json')
            require(all(t[k]==ix[k] for k in ('case_id','source_sha256','reference_sha256')),
                    'private index mismatch '+i)
            for side,archive,h in archives(t):
                require(archive.resolve()==archive and sha(archive.read_bytes())==h,side+' archive '+i)
    return tasks


def build(env,smoke_result,private=False):
    require(env['host']==HOST and env['scope']==SCOPE,'environment change')
    tasks=endpoints(private)
    cases=queue()
    groups=keyed(EX/'P5-MACOS-GROUPS.csv','isolation_group')
    prev=keyed(V4/'decisions.csv',ids=IDS)
    recovered=keyed(EV/'data/recovered/cases.csv',ids=IDS)
    require(len(groups)==109 and Counter(i for g in groups.values() for i in g['members'].split())
            ==Counter(IDS),'group coverage')
    require(len(set(r['batch'] for r in cases.values()))==29,'schedule drift')
    scenes=keyed(V4/'scenarios.csv','scenario_id')
    pilots=load(EX/'admission/review/configurations.csv')
    proposed=defaultdict(list)
    for r in pilots:
        s=scenes[r['scenario_id']]
        require(all(r[k]==s[k] for k in ('a_id','role')), 'pilot mismatch')
        proposed[r['scenario_id']].append(r['configuration'])
    mapped=[]
    for sid,s in scenes.items():
        i=s['a_id']
        require(i in tasks and s['scoring']=='no' and not s['task_id'],'historical scoring')
        if s['role'] in ('profile_probe','supplemental'):
            action='separate'
        elif s['role'] in ('target','compile_target'):
            action='require_mac_pair'
        elif s['origin']=='p2_history':
            action='archive_only'
        elif s['observations']=='matched':
            action='check_mac_scope'
        else:
            action='review_outcome'
        mapped.append(dict(a_id=i,scenario_id=sid,role=s['role'],v4_origin=s['origin'],
            recorded_profiles=s['configurations'],pilot_configs=' '.join(proposed.get(sid,[])),
            macos_action=action,accepted_as_evidence='no'))
    rows=[]
    for i,r in cases.items():
        t=tasks[i]
        g=groups[r['isolation_group']]
        require(i in g['members'].split() and r['usage_wave']==g['usage_wave']
                and set(r['also_check_usage'].split())==set(g['members'].split())-{i}
                and t['status']==r['v4_status']
                and all(t[k]==r[k]==prev[i][k] for k in ('track','isolation_group')), 'roster '+i)
        counts=Counter(x['macos_action'] for x in mapped if x['a_id']==i)
        require(counts['require_mac_pair']==int(r['v4_registered_targets']),'targets '+i)
        rows.append(dict(a_id=i,phase=r['phase'],batch=r['batch'],track=t['track'],
                    isolation_group=r['isolation_group'],usage_wave=r['usage_wave'],v4_status=t['status'],
                    archive_views=recovered[i]['project_views'],prior_entry=recovered[i]['reported_entry'],
                    prior_targets=counts['require_mac_pair'],control_scope_checks=counts['check_mac_scope'],
                    open_issue=r['v4_open_review'],owner=r['first_owner'],next_check=r['first_review'],
                    return_condition=r['recheck_when'],v4_evidence=r['v4_evidence']))
    require(len(mapped)==134 and len(pilots)==23 and sum(x['v4_status']=='阻塞' for x in rows)==50,
            'cutoff drift')
    files={HERE/'environment.json':encoded(env),HERE/'probe.json':encoded(smoke_result),
           HERE/'roster.csv':table(rows),HERE/'scope.csv':table(mapped)}
    inputs=[EX/'P5-MACOS-QUEUE.csv',EX/'P5-MACOS-GROUPS.csv',EX/'admission/review/configurations.csv',
            EV/'data/endpoints.csv',EV/'data/recovered/cases.csv',V4/'tasks.csv',V4/'scenarios.csv',
            V4/'summary.json',V4/'decisions.csv',EX/'bulk/private_check/receipt.json']
    files[HERE/'baseline.json']=encoded(dict(scope=SCOPE,git_base=BASE,environment=fingerprint(env),
            historical=load(V4/'summary.json')['version'],cases=len(rows),groups=len(groups),batches=29,
            roles=Counter(x['role'] for x in mapped),actions=Counter(x['macos_action'] for x in mapped),
            statuses=Counter(x['v4_status'] for x in rows),pilot_pairs=len(pilots),inherited_approvals=0,
            input_sha256={str(p.relative_to(EV)):sha(p.read_bytes()) for p in inputs},
            output_sha256={p.name:sha(b) for p,b in files.items()}))
    return files


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--create',action='store_true')
    p.add_argument('--machine',action='store_true',help='probe the actual host and run a benign std-only smoke test')
    p.add_argument('--private',action='store_true',help='verify all source and reference archives and case indexes')
    a=p.parse_args()
    require(not a.create or a.machine and a.private,'creation requires host and private checks')
    env,checks=(probe(),smoke()) if a.machine else (load(HERE/'environment.json'),load(HERE/'probe.json'))
    compare(build(env,checks,a.private),a.create)
    print('Verified 120 IDs, 109 groups, 134 historical scenarios and 23 pilot configuration pairs.')
