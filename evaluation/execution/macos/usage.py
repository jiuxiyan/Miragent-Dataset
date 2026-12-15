"""P5.26 evidence inventory. Files and absence of matches never establish non-use."""
import argparse
from collections import Counter, defaultdict
from pathlib import Path
import re
import subprocess
import sys

from catalog import (EX, HERE, IDS, PRIVATE, SCOPE, STORE, V4, compare, encoded,
                     fingerprint, keyed, load, queue, require, sha, table)

OUTPUT=HERE/'usage'
ROLES={'harness_entry','functional_test','miri_ub_report','reference_fix_patch',
       'reference_fix_source','source_archive'}
FILES=('usage.bulk.json','decision.bulk.json','record.json','decision.json',
       'usage.mac.json','decision.mac.json','packet.mac.json')


def inventory(methods,old):
    subprocess.run([sys.executable,'-B',str(EX/'bulk/history/check.py'),'--private',str(STORE),
                    '--methods',str(methods)],check=True)
    tasks=keyed(V4/'tasks.csv',ids=IDS)
    formal={t['case_id'].encode():i for i,t in tasks.items()}
    pattern=re.compile(b'|'.join(map(re.escape,formal)))
    owners=defaultdict(set)
    controlled=Counter()
    old_records={}
    for i,task in tasks.items():
        ix=load(STORE/'cases'/i/'index.json')
        require(ix['review_status']=='held' and ix['case_id']==task['case_id'],'status changed '+i)
        for m in ix['members']:
            if m['sha256']!=sha(b'') and ROLES.intersection(m['roles']):
                owners[m['sha256']].add(i)
        for case in (STORE/'cases'/i,PRIVATE/'cases'/i):
            for name in FILES:
                f=case/name
                if f.is_file() or f.is_symlink(): controlled[name]+=1
        f=old/i/'record.json'
        require(f.is_file() and not f.is_symlink(),'unavailable prior file')
        record=load(f)
        require(all(record[k]==task[k] for k in ('case_id','track','source_sha256')), 'old identity')
        require(not any(record['review'][k] for k in ('approved','reviewer','inputs_redacted')),
                'nonblank legacy record requires independent adjudication')
        old_records[i]=sha(f.read_bytes())
    require(not controlled,'changed live records require new review')
    # Compare only identifiers and SHA-256s. Do not export paths, text, names or test bodies.
    inputs={}
    hits=defaultdict(set)
    projects=['ub_example_library','heldout_eval_private_cve','halurust','experiments',
              'Miragent-main/ub_example_library','Miragent-main/heldout_eval_private_cve',
              'Miragent-artifact-anonymous/ub_example_library','Miragent-artifact-anonymous/heldout_eval_private_cve',
              'Miragent-artifact-anonymous/miragent','Miragent-artifact-anonymous/scripts']
    for name in projects:
        base=methods/name
        require(base.is_dir(), 'missing historical method input')
        for f in sorted(base.rglob('*')):
            if f.suffix not in ('.py','.json','.csv','.rs','.jsonl','.md','.txt','.toml'): continue
            if f.is_symlink() or not f.is_file() or {'target','.git','__pycache__'} & set(f.parts):continue
            data=f.read_bytes()
            h=sha(data)
            inputs[str(f.relative_to(methods))]=h
            for i in owners.get(h,[]):hits[i].add('file_sha256')
            for match in pattern.findall(data):hits[formal[match]].add('case_id')
            for key in re.findall(rb'(?<![a-f0-9])[a-f0-9]{64}(?![a-f0-9])',data):
                for i in owners.get(key.decode(),[]):hits[i].add('listed_sha256')
    return dict(scope=SCOPE,method_files=len(inputs),method_set_digest=fingerprint(inputs),
                historical_evidence_digests=len(owners),matching_ids={i:sorted(s) for i,s in hits.items()},
                legacy_records=len(old_records),legacy_digest=fingerprint(old_records),legacy_approvals=0,
                live_record_files=dict(controlled),authenticated_usage=0,independent_decisions=0)


def render(summary):
    base=keyed(EX/'next/remaining/groups/usage.csv',ids=IDS)
    history=keyed(EX/'bulk/history/evidence.csv',ids=IDS)
    groups=keyed(EX/'P5-MACOS-GROUPS.csv','isolation_group')
    require(summary['scope']==SCOPE and summary['legacy_records']==120 and
            not any(summary[k] for k in ('legacy_approvals','live_record_files','authenticated_usage',
                                         'independent_decisions')), 'P5.26 is a historical cutoff')
    report=[]
    for g,group in groups.items():
        ids=group['members'].split()
        require(all(history[i]['tuning']=='unknown' and base[i]['isolation_group']==g for i in ids),'group use')
        report.append(dict(usage_wave=group['usage_wave'],isolation_group=g,members=group['members'],
                traceable_metadata=sum(int(base[i]['uniquely_attributed_json']) for i in ids),
                prior_calibration=group['prior_calibration'],review_needed=group['open_review'],
                overlap_review=' '.join(i for i in ids if i in summary['matching_ids']),
                usage='unknown',authority='unconfirmed',review='not_submitted',
                usage_owner='研究与方法负责人',review_owner='独立复核人待核实',
                basis=group['usage_evidence']))
    require(len(report)==109 and Counter(i for r in report for i in r['members'].split())==Counter(IDS),
            'missing use scope')
    return {OUTPUT/'inventory.json':encoded(summary),OUTPUT/'groups.csv':table(report)}


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--methods',type=Path)
    ap.add_argument('--old-records',type=Path)
    ap.add_argument('--create',action='store_true')
    a=ap.parse_args()
    require(bool(a.methods)==bool(a.old_records) and (not a.create or a.methods),'both inputs required')
    result=inventory(a.methods.resolve(),a.old_records.resolve()) if a.methods else load(OUTPUT/'inventory.json')
    compare(render(result),a.create)
    print('109 groups with no authenticated declarations. Historical matches to inspect:', len(result['matching_ids']))
