"""Replay frozen Cargo lock and tree selection offline. Do not build or execute package code."""
from collections import Counter
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

from catalog import (EX,HERE,PRIVATE,HOST,archives,compare,encoded,endpoints,fingerprint,
                     keyed,load,probe,queue,require,sha,table)
from projects import WORK,extract,environment,manifest,choices,check_graph

FOLDER=HERE/'dependencies'


def replay(t,side,path,digest):
    i=t['a_id']
    src=WORK/i/side
    spec=load(src/'result.json')
    require((spec['a_id'],spec['side'],spec['host'],spec['result'],spec['archive'])==
            (i,side,HOST,'verified',digest),'bad endpoint')
    cfg=choices(t)
    require(cfg==spec['profile'] and (src/'Cargo.toml').read_bytes()==manifest(t['crate'],cfg),'profile mismatch')
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp).resolve()
        tree=extract(path,digest,root/'subject')
        require(fingerprint(tree)==spec['tree'],'package changed')
        client=root/'client'
        (client/'src').mkdir(parents=True)
        (client/'src/main.rs').write_text('fn main() {}\n')
        for file in ('Cargo.toml','Cargo.lock'):(client/file).write_bytes((src/file).read_bytes())
        def run(args):
            return subprocess.check_output(['cargo',*args,'--offline','--locked'],cwd=client,
                       env=environment(root),stderr=subprocess.PIPE,timeout=120)
        data=json.loads(run(['metadata','--format-version','1','--filter-platform',HOST]))
        raw,feature=check_graph(t,side,root,data)
        graph=load(src/'graph.json')
        require(fingerprint(raw)==fingerprint(graph)==spec['graph'] and feature==spec['active'],'unreproducible graph')
        selected=run(['tree','--target',HOST,'--edges','normal,build','--prefix','none','--format','{p}'])
        require(sha((client/'Cargo.lock').read_bytes())==spec['locked'],'changed lock')
        actual={tuple(x.split()[:2]) for x in selected.decode().splitlines()}
        meta={(r['package'][0],'v'+r['package'][1]) for r in graph}
        require(actual<=meta and meta-actual==set(map(tuple,spec.get('metadata_only',[]))),'active set mismatch')
        pins={r['digest'] for r in graph if r['sources']=='registry'
              and (r['package'][0],'v'+r['package'][1]) in actual}
        return dict(a_id=i,side=side,profile_origin=cfg['origin'],prior_profiles=cfg['prior_profiles'],
                    archive_sha256=digest,source_tree=spec['tree'],lock_sha256=spec['locked'],graph_sha256=spec['graph'],
                    metadata_registry=spec['registry'],normal_build_registry=len(pins),
                    metadata_only=len(meta-actual),active_feature_digest=fingerprint(feature),
                    active_pin_digest=fingerprint(sorted(pins)),offline_recheck='matched'),pins


def collect():
    require(probe()==load(HERE/'environment.json'),'wrong host')
    tasks=endpoints(private=True)
    rows=[]
    details=[]
    unique=set()
    old=set(keyed(EX/'next/remaining/missing-union.csv','sha256'))
    for i,r in queue().items():
        t=tasks[i]
        both=[]
        for side,path,h in archives(t):
            row,pins=replay(t,side,path,h)
            both.append(pins)
            rows.append(row)
            unique.update(pins)
        a,b=both
        details.append(dict(a_id=i,batch=r['batch'],old_active=len(a),reference_active=len(b),shared=len(a&b),
                            old_only=len(a-b),reference_only=len(b-a),legacy_missing_selected=len((a|b)&old),
                            prior_entry=load_prior[i]['prior_entry'],review_status='unscored'))
    return rows,details,sorted(unique),sorted(unique & old)


def report():
    a,b,c,d=collect()
    require(len(a)==240 and len(b)==120,'partial dependency results')
    record=dict(target=HOST,cases=len(b),endpoint_checks=len(a),distinct_registry_archives=len(c),
                selected_previously_missing=len(d),selected_digest=fingerprint(c),
                side_pairs_with_equal_dependency_sets=sum(x['old_only']==x['reference_only']==0 for x in b),
                metadata_only_refs=sum(r['metadata_only'] for r in a),
                profiles=Counter(r['profile_origin'] for r in a),
                label='Independent current-platform client locks. No archived lock was overwritten.',
                original_targets_run=0)
    return {FOLDER/'endpoints.csv':table(a),FOLDER/'pairs.csv':table(b),FOLDER/'summary.json':encoded(record),
            FOLDER/'overlap.csv':table([x for x in load(EX/'next/remaining/missing-union.csv') if x['sha256'] in d])}


load_prior=keyed(HERE/'roster.csv')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--create',action='store_true')
    opt=p.parse_args()
    compare(report(),opt.create)
    print(load(FOLDER/'summary.json'))
