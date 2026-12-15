"""Reconcile registry metadata with exact pins. Controlled mode queries manifests only."""
import argparse
import json
import re
import sys
import tempfile
from pathlib import Path
from collections import Counter, defaultdict

HERE = Path(__file__).resolve().parent
EX = HERE.parents[1]
sys.path.insert(0, str(EX / 'admission'))
from common import compare, encoded, keyed, load, require, sha, table, unique_json

UNION = EX / 'next/remaining/missing-union.csv'
REG = HERE / 'registry.jsonl'


def supplements(pins):
    extra = {}
    for raw in REG.read_text().splitlines():
        row = json.loads(raw, object_pairs_hook=unique_json)
        rec = json.loads(row['line'], object_pairs_hook=unique_json)
        h = rec['cksum']
        p = pins[h]
        name = p['crate']
        prefix = (str(len(name)) if len(name) < 3 else '3/' + name[0] if len(name) == 3
                  else name[:2] + '/' + name[2:4])
        require(row['path'] == (prefix + '/' + name).lower() and h not in extra and
                rec['name'] == name and rec['vers'] == p['version'] and
                re.fullmatch('[a-f0-9]{40}', row['blob']) and
                isinstance(rec['deps'], list) and isinstance(rec['features'], dict) and
                isinstance(rec['yanked'], bool), 'unbound registry record')
        extra[h] = row
    return extra


def controlled(pins, extra):
    sys.path.insert(0, str(EX / 'next/remaining/dependencies'))
    import audit as dep
    cargo = Path.home() / '.cargo'
    private = EX.parents[2] / 'Miragent-A120-private'
    tools = Path.home() / '.rustup/toolchains/nightly-aarch64-apple-darwin/bin'
    index, = (cargo / 'registry/index').glob('index.crates.io-*')
    cache = cargo / 'registry/cache' / index.name
    registry = keyed(dep.BASE / 'dependencies.csv', 'sha256')
    missing = {h: dict(p, origin='missing') for h,p in pins.items()}
    archives, sources = dep.archive_catalog({**registry, **missing}, cache, private)
    require(not set(pins).intersection(archives), 'new archive: re-evaluate affected views')
    stages, local = [], []
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td).resolve()
        overlay = tmp / index.name
        overlay.mkdir()
        (overlay/'config.json').write_bytes((index/'config.json').read_bytes())
        additions = defaultdict(list)
        for h, p in pins.items():
            rec, status = dep.read_sparse(index,p)
            require((not rec) == (h in extra), 'registry cache changed')
            local.append(dict(sha256=h, local_index=status, archive='missing'))
            if not rec:
                additions[extra[h]['path']].append((p['version'],extra[h]['line']))
        for name in set(dep.index_key(p['crate']) for p in [*registry.values(),*pins.values()]):
            rel = Path('.cache') / name
            f = index / rel
            require(not f.is_symlink(), 'invalid sparse file')
            if not f.is_file() and name not in additions:
                continue
            b = f.read_bytes() if f.is_file() else b'\x03\x02\x00\x00\x00etag: "offline"\x00'
            require(b.endswith(b'\0'), 'sparse format')
            for v, line in additions.get(name, []):
                b += v.encode()+b'\0'+line.encode()+b'\0'
            (overlay/rel).parent.mkdir(exist_ok=True,parents=True)
            (overlay/rel).write_bytes(b)
        for p in pins.values():
            require(dep.read_sparse(overlay,p)[1]=='indexed', 'incomplete overlay')
        for item in dep.blocked_views(private,registry):
            stages.append(dep.inspect_view(item,registry,overlay,archives,tools,tmp))
    return {HERE/'views.csv': table(stages), HERE/'inventory.csv': table(local)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--private', action='store_true')
    parser.add_argument('--create', action='store_true')
    args = parser.parse_args()
    pins = keyed(UNION,'sha256')
    extra = supplements(pins)
    if args.private:
        compare(controlled(pins,extra), args.create)
    inv = keyed(HERE/'inventory.csv','sha256',set(pins))
    require(len(pins)==147 and len(extra)==50 and
            all(x['archive']=='missing' and (x['local_index']!='indexed')==(h in extra)
                for h,x in inv.items()), 'pin mismatch')
    old = keyed(EX/'next/remaining/dependencies/views.csv','view')
    new = keyed(HERE/'views.csv','view',set(old))
    hits = defaultdict(set)
    for k,x in new.items():
        require(all(x[f]==old[k][f] for f in ('a_id','binding','lock_sha256','locked_version','p4')),
                'changed manifest')
        if x['metadata_code']:
            require(x['lock_unchanged']=='yes', 'changed lock')
        if x['result']=='filtered_metadata_matched':
            require(x['metadata_code']==x['tree_code']=='0' and len(x['active_pins_digest'])==64, 'graph')
            hits[x['a_id']].add(x['binding'])
    out = dict(case_count=len({i for p in pins.values() for i in p['cases'].split()}),
               pins=len(pins), baseline_index=dict(Counter(x['local_index'] for x in inv.values())),
               added_index_records=len(extra), exact_archives_added=0, registry_sha256=sha(REG.read_bytes()),
               union_sha256=sha(UNION.read_bytes()), platform='aarch64-apple-darwin',
               views=dict(Counter(x['result'] for x in new.values())),
               pairs=sorted(i for i,sides in hits.items() if sides=={'old','reference'}),
               builds=0, approvals=0)
    compare({HERE/'summary.json':encoded(out)},args.create)
    print(out)


if __name__=='__main__':
    main()
