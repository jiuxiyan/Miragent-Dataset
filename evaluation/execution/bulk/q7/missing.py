"""Targeted metadata-only lookup. Does not open historical inputs, logs or remote URLs."""
import csv
import io
import json
from pathlib import Path
import re
import sys
import zipfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'q6'))
from provenance import ROOT, DATA, REC, EX, EMPTY, cohort, load, keyed, sha, table, compare, require

HERE = Path(__file__).resolve().parent
MISSING = ['A-002','A-004','A-028','A-039','A-040','A-041']


def lookup():
    report = ROOT/'Miragent-Recovered-All-Materials'/'inventory-and-report'/'Miragent-Recovery-Inventory-and-Audit.zip'
    require(report.is_file() and not report.is_symlink() and
            sha(report.read_bytes()) == load(REC/'summary.json')['audit_sha256'], 'archive audit')
    with zipfile.ZipFile(report) as z:
        rows = list(csv.DictReader(io.StringIO(z.read('recovery/Miragent-Recovery-Archive-Index.csv').decode('utf-8-sig'))))
        hist = keyed([json.loads(t) for t in z.read('historical-source/original-a120.jsonl').splitlines()], 'case_id')
        sources = keyed(json.loads(z.read('audit/packaged-all.json')), 'artifact_id')
    require(len(rows) == 431 and set(sources)==set(keyed(rows,'artifact_id')), 'unexpected source scope')
    prior = load(EX/'next/remaining/recovery/snapshot.json')
    ep = keyed(DATA/'endpoints.csv')
    q = cohort(7)
    result = []
    pins = set()
    base = ROOT.parent/'Miragent-A120-private'
    for i in MISSING:
        cid = ep[i]['case_id']
        h = hist[cid]
        snapshot = prior['missing_batches'][i]
        batch = h['snapshot_batch']
        require(snapshot['batch']==batch==q[i]['source_batch'], i+' batch')
        short = 'B'+batch.split('-')[-1]
        pattern = re.compile(r'(?<![a-z0-9])(?:'+re.escape(short)+'|'+re.escape(batch)+r')(?![a-z0-9])',re.I)
        named = sum(bool(pattern.search(str(x.get('batch')))) for row in sources.values() for x in row['sources'])
        declared = [r for r in rows if cid in r['declared_case_ids'].split('|')]
        indexed = [r for r in rows if cid in r['case_ids'].split('|')]
        require(len(declared)==snapshot['multi_case_declarations']==65 and named==0 and
                all('|' in r['declared_case_ids'] for r in declared), i+' new primary evidence')
        require(len(indexed)==1 and indexed[0]['category']=='repair_inputs' and
                set(indexed[0]['case_ids'].split('|'))==set(hist), i+' package coverage')
        idx = load(base/'cases'/i/'index.json')
        require(idx['case_id']==cid and not idx['projects'] and
                {x['artifact_id'] for x in idx['members']}=={indexed[0]['artifact_id']} and
                all(not {'functional_test','harness_entry'}.intersection(x['roles']) for x in idx['members']),
                i+' case-specific material changed')
        keys = []
        if i in ('A-002','A-004'):
            keys = [h[k] for k in ('technical_audit_sha256','input_binding_sha256','exact_patch_sha256')]
        if i=='A-041':
            keys = [h['bounded_dedup']['previous_manifest_sha256']]
        for x in keys:
            require(re.fullmatch('[0-9a-f]{64}',x) and x!=EMPTY and x not in pins, 'invalid lookup key')
            pins.add(x)
            p = base/'objects'/x[:2]/x
            require(not p.exists() and not p.is_symlink() and not any(r['sha256']==x for r in rows),
                    i+' new matching digest, review attribution')
        empty = 0
        if i in ('A-039','A-040','A-041'):
            ctrl = h['negative_controls']
            if isinstance(ctrl,dict):
                ctrl = ctrl['controls']
            require(all(x['sha256']==EMPTY for x in ctrl), i+' nonempty material')
            empty = len(ctrl)
            require(empty==prior['empty_control_markers'][i],i+' control metadata')
        result.append(dict(a_id=i, source_batch=batch, source_batch_matches=named,
                           multirecord_declarations=len(declared), all_case_package_rows=len(indexed),
                           full_digest_queries=len(keys), whole_object_hits=0, empty_markers=empty,
                           new_project_views=0))
    require(len(pins)==7,'historical key coverage')
    return result


def check(results):
    by_id=keyed(results,ids=MISSING)
    q=cohort(7)
    require([int(by_id[i]['full_digest_queries']) for i in MISSING]==[3,3,0,0,0,1] and
            [int(by_id[i]['empty_markers']) for i in MISSING]==[0,0,0,6,7,7], 'targeted query counts')
    for i,x in by_id.items():
        require(x['source_batch']==q[i]['source_batch'] and int(x['multirecord_declarations'])==65 and
                int(x['all_case_package_rows'])==1 and all(int(x[k])==0 for k in
                ('source_batch_matches','whole_object_hits','new_project_views')), i+' new history')


if __name__=='__main__':
    results=lookup()
    check(results)
    compare({HERE/'missing.csv':table(results)}, '--create' in sys.argv)
    print('Six source-batch lookups and seven digest lookups. No new whole-object match.')
