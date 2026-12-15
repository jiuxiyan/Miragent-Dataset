"""Check the candidate cut in a fresh checkout. Public mode needs no evaluator files or network."""
import argparse
from collections import Counter
from pathlib import Path
import subprocess
import sys

from catalog import EX,HERE,IDS,PRIVATE,SCOPE,V4,compare,encoded,fingerprint,keyed,load,require,sha

VERSION='v1-candidate.5'
D=HERE/VERSION
FILES={'approved.csv','changes.csv','checks.json','decisions.csv','exclude.csv','hold.csv','independent.json',
       'merge.csv','scored.csv','summary.json','development.csv'}


def verify_candidate(d=D):
    require(d.resolve()==d and {p.name for p in d.iterdir()}==FILES|{'digests.json'},'unexpected release contents')
    hashes=load(d/'digests.json')
    require(set(hashes)==FILES and all((d/k).is_file() and (d/k).resolve()==d/k and
            sha((d/k).read_bytes())==v for k,v in hashes.items()),'candidate checksum mismatch')
    m=load(d/'summary.json')
    independent=load(d/'independent.json')
    audit=load(HERE/'reconciliation/cut.json')
    baseline=load(HERE/'baseline.json')
    require(m['scope']==SCOPE and m['version']==VERSION and m['state']=='candidate_only' and
            m['catalog']==audit['catalog_sha256'] and m['environment']==baseline['environment'] and
            m['applied_authority'] is None and m['repair_rate'] is None and m['net_change'] is None and
            not m['changes'] and m['cases']==120 and m['groups']==109 and
            m['frozen_tasks']==m['authorized_tasks']==0 and m['gap_to_114']==114 and m['gap_to_120']==120,
            'unexpected candidate status')
    require(independent['scenarios']==audit['scenarios']==138 and independent['required_pairs']==0
            and independent['cases']==120 and independent['groups']==109 and independent['tasks']==[] and
            independent['score_sha256']==audit['score_sha256']==fingerprint([]) and
            independent['dispositions_sha256']==audit['dispositions_sha256'] and
            independent['summary']==dict(compile=0,runtime=0,signed=0,ready=0,held=120),'score mismatch')
    require(load(d/'checks.json')==[] and all(not load(d/(k+'.csv')) for k in
            ('approved','changes','scored','exclude','merge','development')),'unexpected scored or excluded record')
    rows=keyed(d/'decisions.csv',ids=IDS)
    require(rows==keyed(d/'hold.csv',ids=IDS),'incorrect hold set')
    base=keyed(HERE/'reconciliation/roster.csv',ids=IDS)
    for i,r in rows.items():
        reference=base[i]
        require(r['isolation_group']==reference['group'] and
                all(r[k]==reference[k] for k in ('track','usage','technical','handoff','signed','decision','scope_sha256'))
                and not any(r[k] for k in ('task_id','decision_sha256','handoff_sha256','objective_sha256'))
                and r['ready']=='False','changed decision '+i)
    for track,count in (('compile',4),('runtime',116)):
        observed=[r for r in rows.values() if r['track']==track]
        value=m['track_counts'][track]
        require(value['candidates']==count==len(observed) and value['official_denominator'] is None and
                value['repair_rate'] is None and value['technical']==sum(x['technical']=='True' for x in observed)
                and all(value[k]==0 for k in ('ready_awaiting_handoff','submitted_awaiting_decision','returned',
                                               'signed','admitted','frozen')),'incorrect denominator')
    return sha((d/'digests.json').read_bytes())


def control_counts():
    # The same technical check may be referred to in several historical stages.
    batch=HERE/'batches'
    receipts=[r for p in sorted(batch.glob('P5.*/original.csv'))+
              [batch/'P5.36/late.csv',batch/'P5.36/alternative-records.csv'] for r in load(p)]
    unique={(r['a_id'],r['side'],r['source_manifest'],r['lock']) for r in receipts}
    by_id=Counter(r['a_id'] for r in receipts)
    details=keyed(batch/'P5.36/revisit.csv',ids=IDS)
    require(len(receipts)==284 and len(unique)==70 and all(int(details[i]['additional_locked_observations'])==by_id[i]
            for i in IDS),'archived project evidence mismatch')
    require(len(set((x['a_id'],x['run'],x['view'],x['role']) for x in receipts))==len(receipts)
            and all(x['compile']==x['miri']=='pass' for x in receipts),'duplicate or unmatched recording')
    partial=load(batch/'P5.34/contracts.csv')
    expanded=load(batch/'P5.36/contracts.csv')
    require(len([r for r in partial if r['a_id']=='A-082'])==2 and
            all(x in expanded for x in partial if x['a_id']=='A-082'),'historical subset no longer reconciles')
    require(len(load(HERE/'provenance/compiler.csv'))==240 and
            len(load(HERE/'dependencies/endpoints.csv'))==240,'incomplete endpoint coverage')


def run(cmd):
    result=subprocess.run([sys.executable,'-B',*cmd.split()],cwd=EX,capture_output=True,text=True,timeout=900)
    if result.returncode:
        sys.stderr.write(result.stdout[-400:]+result.stderr[-1400:])
        raise ValueError('failed check '+cmd)
    print('verified',cmd,flush=True)


def suite(private=False):
    for name in ['catalog','usage','locked','observations','attempts','provenance','history_links',
                 'review_copies','triage','reconcile_macos','compile_views','test_release','test_reconcile']:
        run('macos/'+name+'.py')
    run('bulk/intake/test_check.py')
    if private:
        run('bulk/private_check/verify_private.py --release bulk/v1-candidate.4')
        for cmd in ['catalog.py --private','recovery.py','recheck.py','locked.py --private',
                    'observations.py --private','attempts.py --private','priority.py','pilot.py',
                    'provenance.py --private','original_checks.py --phase P5.32','original_checks.py --phase P5.35',
                    'compile_views.py --private --receipts','pins.py','readset.py --phases P5.34','readset.py',
                    'visibility.py','review_copies.py --private','late_views.py','alternatives.py --receipts',
                    'library.py','library.py --late','history_links.py --private','triage.py --private',
                    *['checkpoint.py --phase P5.'+str(n) for n in range(32,37)],
                    'reconcile_macos.py --private','release.py --version '+VERSION]:
            run('macos/'+cmd)
        from priority import supplementary
        compare({HERE/'batches/P5.34/supplementary.csv':supplementary(['A-104'],'aux34')})
    control_counts()
    print(VERSION,'candidate-only manifest',verify_candidate())


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--private',action='store_true',help='revalidate this unsigned cut using the local evaluator files')
    opt=p.parse_args()
    suite(opt.private)
