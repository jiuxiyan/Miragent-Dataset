"""P5.4 inventory checks. Only archive metadata, stream hashes and existing evaluator receipts.
No extraction, Rust execution, diagnostic parsing or scoring. Python 3.9+.
"""
import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import io
import json
from pathlib import Path, PurePosixPath
import re
import struct
import tarfile
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
PINS = 'a2e76202571b322baf60f7c982778cefd6a4588fb0dcdbeffc45e3863709ebb3'
OUTPUT_PINS = {'snapshot.json': '5092b8a227f4681ada29c1731a128c1093f88a8efff31205f2d66f4b7f9c5b68', 'builder.csv': '99c21e200cb1a12f879b1e8f766aae5dd8077aedeea9c33ebf3779c88070da6a'}
REPORT = '8de5a79e9df373980872b542a628ee65bdaca1f200b27acd669f93ab293e7155'
MISSING = ['A-%03d' % n for n in (2, 4, 28, 39, 40, 41)]
BUILD = 'A-045'
CONTROL = 'A-089'
SUBJECTS = MISSING + [BUILD]
ARCHIVE_COUNT = 431
EMPTY = sha256(b'').hexdigest()


def need(test, label):
    if not test:
        raise ValueError(label)


def digest(raw):
    return sha256(raw).hexdigest()


def hash_stream(f):
    h = sha256()
    for block in iter(lambda: f.read(1024 * 1024), b''):
        h.update(block)
    return h.hexdigest()


def checked(p, pin):
    need(not p.is_symlink() and p.is_file(), 'missing input')
    b = p.read_bytes()
    need(digest(b) == pin, 'wrong input bytes')
    return b


def table(b):
    return list(csv.DictReader(io.StringIO(b.decode('utf-8-sig'), newline='')))


def csv_bytes(rows):
    f = io.StringIO(newline='')
    writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return f.getvalue().encode('utf-8-sig')


def data():
    d = {}
    for name, h in json.loads(checked(HERE / 'inputs.json', PINS)).items():
        b = checked(ROOT / name, h)
        d[Path(name).name] = table(b) if name.endswith('.csv') else (
            [json.loads(x) for x in b.splitlines()] if name.endswith('.jsonl') else json.loads(b))
    return d


def by_id(rows, field='a_id'):
    out = {x[field]: x for x in rows}
    need(len(out) == len(rows), 'ambiguous row')
    return out


class Window:
    """Bounded seekable slice for a stored zip member. Does not interpret member paths."""
    def __init__(self, source, start, size):
        self.source, self.start, self.size, self.pos = source, start, size, 0

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, n, mode=0):
        new = (0, self.pos, self.size)[mode] + n
        if new < 0 or new > self.size:
            raise OSError("outside member")
        self.pos = new
        return new

    def read(self, n=-1):
        self.source.seek(self.start + self.pos)
        available = self.size - self.pos
        b = self.source.read(available if n < 0 else min(available, n))
        self.pos += len(b)
        return b


def window(outer, row):
    item = outer.getinfo(row['delivery_member'])
    need(item.compress_type == zipfile.ZIP_STORED and item.file_size == int(row['file_size'])
         and item.compress_size == item.file_size, 'wrong outer member')
    f = outer.fp
    f.seek(item.header_offset)
    header = f.read(30)
    need(header[:4] == b'PK\x03\x04', 'wrong local header')
    a, b = struct.unpack('<HH', header[26:])
    body = Window(f, item.header_offset + 30 + a + b, item.file_size)
    need(hash_stream(body) == row['sha256'], 'artifact hash mismatch')
    body.seek(0)
    return body


def release_files(raw, pin):
    need(digest(raw) == pin, 'release bytes changed')
    files = {}
    with tarfile.open(fileobj=io.BytesIO(raw), mode='r:gz') as tf:
        for member in tf:
            if member.isfile():
                name = member.name.split('/', 1)[1]
                need(name not in files and member.size < 10000000, 'ambiguous release file')
                with tf.extractfile(member) as f:
                    files[name] = hash_stream(f)
    return files


def metadata(recovered, inputs):
    report = recovered / 'inventory-and-report' / 'Miragent-Recovery-Inventory-and-Audit.zip'
    with zipfile.ZipFile(io.BytesIO(checked(report, REPORT))) as z:
        catalog = table(z.read('recovery/Miragent-Recovery-Archive-Index.csv'))
        archive = json.loads(z.read('audit/all-archive-content-index.json'))
        sources = json.loads(z.read('audit/packaged-all.json'))
        results = json.loads(z.read('audit/additional-source-results.json'))
        history = by_id([json.loads(line) for line in z.read(
            'historical-source/original-a120.jsonl').splitlines()], 'case_id')
    manifest = by_id(archive, 'artifact_id')
    need(len(catalog) == len(manifest) == len(sources) == ARCHIVE_COUNT, 'catalog size')
    need(set(by_id(catalog, 'artifact_id')) == set(manifest) == set(by_id(sources, 'artifact_id')),
         'catalog identities')
    for row in catalog:
        ref = manifest[row['artifact_id']]
        need(ref['sha256'] == row['sha256'] and ref['bytes'] == int(row['file_size']), 'archive identity')
    ep = by_id(inputs['endpoints.csv'])
    ids = {ep[i]['case_id']: i for i in SUBJECTS}
    h = {i: history[cid] for cid, i in ids.items()}
    refs = by_id(inputs['reference-archives.csv'])
    p4 = by_id(inputs['cases.csv'])
    for i, item in h.items():
        check = item.get('published_archive_checks', item.get('package_releases'))
        for ver, col in [('version','source_sha256'),('reference_endpoint','reference_sha256')]:
            role = check[ep[i][ver]]
            need(role.get('sha256', role.get('archive_sha256')) == ep[i][col], 'release endpoint')
        need(refs[i]['sha256'] == ep[i]['reference_sha256'] and
             p4[i]['recovery'] == ('builder_record' if i == BUILD else 'missing'), 'recovery scope')
    labels = [src for src in results if src['status'] == 'unavailable' and src['http_status'] == 404]
    batches = {}
    for i in MISSING:
        short = 'B' + h[i]['snapshot_batch'].split('-')[-1]
        pattern = re.compile(r'(?<![0-9a-z])(?:' + re.escape(short) + '|' +
                             re.escape(h[i]['snapshot_batch']) + r')(?![0-9a-z])', re.I)
        unavailable = [x for x in labels if pattern.search(x['label'])]
        batch_rows = sum(pattern.search(str(src.get('batch'))) is not None
                         for obj in sources for src in obj['sources'])
        broad = [t for t in archive if ep[i]['case_id'] in t.get('declared_case_ids', [])]
        bound = [t for t in archive if ep[i]['case_id'] in t.get('bound_case_ids', [])]
        need(all(len(t['declared_case_ids'])>1 for t in broad) and not bound and not batch_rows,
             'new direct evidence')
        batches[i] = dict(batch=h[i]['snapshot_batch'], multi_case_declarations=len(broad),
                          bound_originals=len(bound),matching_source_batches=batch_rows,
                          historical_404=len(unavailable))
    return catalog, archive, h, ep, batches


def check_prefix(raw, pin, a, prior, line):
    if a != 'A-041':
        return False
    need(line == 115 and prior[-2:] == ['A-039','A-040'], 'wrong cluster order')
    return digest(raw) == pin


def jsonl_scan(h, ep, inputs):
    expected = {ep[i]['case_id'].encode():i for i in SUBJECTS}
    ids = {k.decode():v for k,v in expected.items()}
    source = by_id(inputs['input_manifest.jsonl'])
    anchor = h['A-041']['bounded_dedup']['previous_manifest_sha256']
    seen, exact, package, prefixes = set(), Counter(), Counter(), set()
    out = Counter()

    def accept(raw, origin):
        out['copies'] += 1
        pin = digest(raw)
        if pin in seen:
            return
        seen.add(pin)
        out['unique'] += 1
        if not any(k in raw for k in expected):
            return
        prior, off = [], 0
        for n, line in enumerate(raw.splitlines(keepends=True)):
            if any(k in line for k in expected):
                r = json.loads(line)
                if isinstance(r,dict) and r.get('case_id') in ids:
                    i = ids[r['case_id']]
                    if r == h[i]:
                        exact[i] += 1
                        if check_prefix(raw[:off], anchor, i, prior, n):
                            prefixes.add(pin)
                            out['prefix_' + origin] += 1
                        prior.append(i)
                    else:
                        need(r == source[i] and r['source_sha256'] == ep[i]['source_sha256'],
                             'new manifest version')
                        package[i] += 1
            off += len(line)

    def finish():
        need(exact == {i:(68 if i == BUILD else 63) for i in SUBJECTS}, 'case copies changed')
        need(package == {i:1 for i in SUBJECTS} and len(prefixes)==6, 'prefix closure')
        return dict(out, exact_rows=exact, input_index_rows=package, prefix_unique=len(prefixes))
    return accept, finish


def validate_package(rows, ep, i):
    descriptors = [(k,d) for k,d in rows.items() if d.get('identity')==ep[i]['case_id']]
    need(len(descriptors)==1, 'ambiguous descriptor')
    name, desc = descriptors[0]
    need(desc['crate']==ep[i]['crate'] and desc['version']==ep[i]['version'], 'wrong package')
    parent = PurePosixPath(name).parent
    siblings = {k:v for k,v in rows.items() if PurePosixPath(k).parent==parent}
    need(len(siblings)==3 and {PurePosixPath(k).suffix for k in siblings}=={'.json','.rs','.crate'},
         'not a three-piece bundle')
    by_ext = {PurePosixPath(k).suffix:v['hash'] for k,v in siblings.items()}
    need(by_ext['.crate']==ep[i]['source_sha256'], 'wrong bundled archive')
    return desc, by_ext


def input_bundles(z, ep, aid, conflict_hash, packages):
    items = {}
    for m in z.infolist():
        if m.is_dir():
            continue
        need(m.filename not in items and m.file_size < 10000000, 'package member')
        raw=z.read(m)
        items[m.filename]={'hash':digest(raw)}
        if m.filename.endswith('.json'):
            d=json.loads(raw)
            if not isinstance(d,dict) or d.get('case_id') not in (ep[BUILD]['case_id'],ep['A-111']['case_id']):
                continue
            items[m.filename].update(identity=d['case_id'],crate=d['crate_name'],
                  version=d['vulnerable_version'],flags=d.get('miri_flags'),
                  deps=d.get('resolved_dependency_versions'))
    packages[aid]=validate_package(items, ep, BUILD)
    if aid in {'ART-0035','ART-0036'}:
        _, fields=validate_package(items,ep,'A-111')
        need(fields['.rs']==conflict_hash,'A-111 identity drift')


def collision(archive, h, ep):
    targets = {}
    for i in ('A-028','A-039'):
        path = PurePosixPath(h[i]['poc_path']).parts
        hashes=set()
        for obj in archive:
            for m in obj['members']:
                pin=PurePosixPath(m['member'].split('::')[-1]).parts
                if len(pin)<3 or m['sha256']==EMPTY or 'harness_entry' not in m['kinds']:
                    continue
                if path[-len(pin):]==pin or pin[-len(path):]==path:
                    hashes.add(m['sha256'])
        need(len(hashes)==1, 'ambiguous match set')
        targets[i]=next(iter(hashes))
    need(len(set(targets.values()))==1, 'candidate suffix conflict changed')
    conflict=targets['A-028']
    owners={cid for t in archive for m in t['members'] if m['sha256']==conflict for cid in m['case_ids']}
    need(owners=={ep['A-111']['case_id']},'unknown owner')
    return conflict


def builder_members(inputs, private):
    path = private/'cases'/BUILD/'index.json'
    idx=json.loads(path.read_bytes())
    need(idx['case_id']==by_id(inputs['endpoints.csv'])[BUILD]['case_id'], 'mislabelled private index')
    correction=by_id(inputs['corrections.csv'])[BUILD]
    items = sorted([x for x in idx['members'] if x['binding']=='builder_receipts'],key=lambda x:x['member'])
    key=[[digest(x['member'].encode()),x['sha256'],x['roles']] for x in items]
    need(len(items)==int(correction['checked_members'])==26 and
         digest(json.dumps(key).encode())==correction['member_set_sha256'] and
         all(x['artifact_id']==correction['artifact_id']=='ART-0053' for x in items),'builder identity')
    return {x['member']:x for x in items}


def supplement(z, items):
    roots=set()
    for n,d in items.items():
        if 'builder_record' in d['roles'] and n.endswith('.json'):
            roots.add(str(PurePosixPath(n).parent)+'/')
    need(len(roots)==4,'four original receipts')
    out={}
    for m in z.infolist():
        if m.is_dir() or (m.filename not in items and not any(m.filename.startswith(d) for d in roots)):
            continue
        need(m.filename not in out and m.file_size<=2000000, 'builder member scope')
        b=z.read(m)
        out[m.filename]=(digest(b),len(b),json.loads(b) if m.filename.endswith('.json') else None)
    need(all(k in out and out[k][0]==x['sha256'] for k,x in items.items()), 'correction bytes')
    return out


def pins_for(h):
    pins = {h[i][k] for i in ('A-002','A-004') for k in
            ('technical_audit_sha256','input_binding_sha256','exact_patch_sha256')}
    pins.add(h['A-041']['bounded_dedup']['previous_manifest_sha256'])
    need(len(pins)==7 and EMPTY not in pins,'unsupported pins')
    return pins


def scan(recovered, private, inputs):
    catalog, arc, h, ep, batches = metadata(recovered, inputs)
    conflict = collision(arc,h,ep)
    items = builder_members(inputs, private)
    stream, finish = jsonl_scan(h,ep,inputs)
    events, members, seen = Counter(), Counter(), set()
    pins=pins_for(h)
    need(not pins.intersection(t['sha256'] for t in arc),'whole artifact hit')
    suffix = re.compile(r'(?<![0-9a-z])B(?:08[1-467]|2026101[4-7]-08[1-467])(?![0-9a-z])',re.I)
    labels=tuple(h[i]['case_id'].lower() for i in MISSING)
    directory_names={PurePosixPath(h[i]['evidence_directory']).name.casefold() for i in MISSING}
    bundle, original = {}, {}
    volumes = by_id(inputs['volumes.csv'],'name')
    need(set(volumes)==set(x['delivery_volume'] for x in catalog),'volume listing')
    for vol,record in volumes.items():
        path=recovered/'materials'/vol
        need(path.stat().st_size==int(record['bytes']) and not path.is_symlink(), 'volume stat')
        with path.open('rb') as reader:
            need(hash_stream(reader)==record['sha256'], 'wrong volume')
        with zipfile.ZipFile(path) as outer:
            need(len(set(outer.namelist()))==len(outer.namelist()), 'outer names')
            for a in [c for c in catalog if c['delivery_volume']==vol]:
                windowed=window(outer,a)
                events['originals']+=1
                aid=a['artifact_id']
                if a['delivery_member'].endswith('.jsonl'):
                    stream(windowed.read(),a['category'])
                if not a['delivery_member'].endswith('.zip'):
                    continue
                with zipfile.ZipFile(windowed) as z:
                    events['zip_artifacts']+=1
                    if aid in {'ART-0032','ART-0033','ART-0034','ART-0035','ART-0036'}:
                        input_bundles(z,ep,aid,conflict,bundle)
                    if aid=='ART-0053':
                        original=supplement(z,items)
                    for m in z.infolist():
                        name=m.filename.casefold()
                        if any(s in name for s in labels) or suffix.search(name) or directory_names.intersection(name.split('/')):
                            raise ValueError('additional candidate name in central directory')
                        events['members']+=1
                        if not m.file_size:
                            events['empty']+=1
                            continue
                        events['nonempty']+=1
                        events['member_bytes']+=m.file_size
                        if name.endswith('.jsonl'):
                            need(m.file_size<5000000,'oversized manifest')
                            b=z.read(m)
                            stream(b,'nested')
                            hsh=digest(b)
                        else:
                            with z.open(m) as f:
                                hsh=hash_stream(f)
                        need(hsh not in pins, 'new whole-file identity match')
                        seen.add(hsh)
                        members[hsh]+=1
    need(events=={'originals':431,'zip_artifacts':209,'members':707107,'empty':10881,
                  'nonempty':696226,'member_bytes':17913493104} and len(seen)==66528,'whole archive scope')
    events['unique_nonempty_digests']=len(seen)
    events['borrowed_entries']=0
    events['whole_file_pins']=len(pins)
    events['whole_file_hits']=0
    discarded={}
    for i in ('A-039','A-040','A-041'):
        cc=h[i]['negative_controls']
        if isinstance(cc,dict):
            cc=cc['controls']
        need(all(x['sha256']==EMPTY for x in cc),'nonempty historical marker')
        discarded[i]=len(cc)
    need(discarded=={'A-039':6,'A-040':7,'A-041':7},'control count')
    return dict(archive=events,jsonl=finish(),empty_control_markers=discarded,missing_batches=batches,
                verified_reference_archives={i:members[ep[i]['reference_sha256']] for i in MISSING}), original, bundle, h


def pair_outputs(step, root, members):
    siblings = [str(PurePosixPath(k).parent) for k,(_,_,obj) in members.items()
                if obj==step and str(PurePosixPath(k).parent.parent)==root]
    need(len(siblings)==1,'missing or duplicate stage receipt')
    prefix=siblings[0]+'/'
    for name in ('stdout','stderr'):
        expected = (step[name+'_sha256'],step[name+'_bytes'])
        need(prefix+name in members and members[prefix+name][:2]==expected,'wrong stage stream')
    return sum(step[name+'_bytes']>0 for name in ('stdout','stderr'))


def package_tree(private, pin):
    b=checked(private/'objects'/pin[:2]/pin,pin)
    return release_files(b,pin)


def builder_check(inputs, private, members, packages, history):
    ep=by_id(inputs['endpoints.csv'])[BUILD]
    need(len(packages)==5 and all(t==packages['ART-0032'] for t in packages.values()),'different packages')
    desc, fields=packages['ART-0032']
    items=builder_members(inputs,private)
    p4={x['receipt_sha256']:x for x in inputs['receipts.csv'] if x['a_id']==BUILD}
    need(len(p4)==4,'expected four builder records')
    old=ep['source_sha256']
    ref=ep['reference_sha256']
    sources={pin:package_tree(private,pin) for pin in (old,ref)}
    need(len(sources[old])==len(sources[ref])==22,'source file count')
    records,registry,tools,configs=[],[],set(),defaultdict(list)
    for path,(h,_,a) in sorted(members.items()):
        if not (path in items and 'builder_record' in items[path]['roles'] and a and 'steps' in a):
            continue
        root=str(PurePosixPath(path).parent)
        links=[pin for n,(pin,_,v) in members.items() if pin in p4 and v==a['steps'][-1]
               and str(PurePosixPath(n).parent.parent)==root]
        need(len(links)==1,'P4 final stage key')
        link=links[0]
        source=a['source_archive_sha256']
        arm='old' if source==old else 'reference'
        version=ep['version' if arm=='old' else 'reference_endpoint']
        need(source in sources and p4[link]['endpoint']==arm and a['rustdx_version']==version, 'endpoint mapping')
        need((a['endpoint']=='old' and arm=='old' and not a['evaluation_overlay_sha256']) or
             (a['endpoint']=='new' and arm=='reference' and
              list(a['evaluation_overlay_sha256'].values())==[ref]),'unexpected evaluated overlay')
        summaries=[obj for k,(_,_,obj) in members.items() if str(PurePosixPath(k).parent)==root and
                   obj and 'input_post_sha256' in obj]
        need(len(summaries)==1, 'post-run snapshot')
        end=summaries[0]
        need(a['pristine_source_files_sha256']==a['post_overlay_source_files_sha256']==
             end['package_files_sha256']==sources[source], 'package tree differed')
        need(a['input_sha256']==end['input_post_sha256'] and
             sorted(a['input_sha256'].values())==sorted(fields.values()) and
             end['generated_trigger_sha256']==fields['.rs'],'source identity')
        need(a['toolchain_pre_sha256']==end['toolchain_post_sha256'] and
             len(a['toolchain_pre_sha256'])==4, 'toolchain drift')
        tools.add((a['builder_sha256'], tuple(sorted(a['toolchain_pre_sha256'].values()))))
        for ext,k in [('.lock','generated_lock_sha256'),('.toml','generated_manifest_sha256')]:
            files=[pin for file,(pin,_,_) in members.items() if file in items and file.endswith(ext) and
                   str(PurePosixPath(file).parent)==root]
            need(files==[end[k]], 'generated project mismatch')
        need(a['actual_Miragent_consumer_tested'] is False and all(a[k] is True for k in
             ('completed','inputs_unchanged','package_source_unchanged_after_overlay','toolchain_unchanged')),
             'historical builder scope changed')
        dep=a['resolved_packages']
        need(len(dep)==47 and len({x['name'] for x in dep})==47 and
             [x['version'] for x in dep if x['name']==ep['crate']]==[version] and
             {x['name']:x['version'] for x in dep if x.get('checksum')}==desc['deps']
             and len(desc['deps'])==45,'dependency metadata')
        registry.append({(x['name'],x['version'],x.get('source'),x.get('checksum')) for x in dep})
        cfg=a['effective_miriflags']
        configs[cfg].append(arm)
        mode='descriptor' if cfg==desc['flags'] else 'alternate'
        need(len(a['steps'])==3 and [x['exit_code'] for x in a['steps']]==[0,0,int(arm=='old')]
             and a['miri_exit_code']==int(arm=='old') and
             all(not x['timed_out'] and x['error'] is None for x in a['steps']),'step statuses')
        streams=sum(pair_outputs(step,root,members) for step in a['steps'])
        old_known={x['sha256'] for x in items.values()}
        new_count=sum(s[k+'_bytes']>0 and s[k+'_sha256'] not in old_known for s in a['steps']
                      for k in ('stdout','stderr'))
        records.append(dict(a_id=BUILD,arm=arm,configuration=mode,verified_release_files=len(sources[source]),
            checked_inputs=3,registered_packages=45,total_packages=47,matching_step_receipts=3,
            output_slots=6,nonempty_output_slots=streams,not_in_prior_correction=new_count,
            recorded_final_exit=a['miri_exit_code'],consumer_verified='no',new_run='no'))
    need(len(records)==4 and len(tools)==1 and len(configs)==2 and desc['flags'] in configs and
         all(sorted(v)==['old','reference'] for v in configs.values()),'builder pair scope')
    need(len(set.intersection(*registry))==46 and len(set.union(*registry))==48, 'package overlap')
    hist=history[BUILD]
    need(hist['repair_input_included'] is True and hist['repair_input_staged'] is False and
         hist['independent_hidden_split'] is False and hist['actual_Miragent_consumer_tested'] is False,
         'historical declaration changed')
    return sorted(records,key=lambda r:(r['configuration'],r['arm']))


def static_control(inputs):
    d=inputs['held.json']
    ep=by_id(inputs['endpoints.csv'])[CONTROL]
    v=[x for x in inputs['views.csv'] if x['a_id']==CONTROL]
    need(len({x['view_sha256'] for x in v})==len(v)==3 and
         Counter((x['binding'],x['manifest_evidence']) for x in v)=={
             ('old','path_equal'):1,('old','suffix_equal'):1,('reference','path_equal'):1},'view mapping')
    need(all(x['metadata']=='metadata_matched' and x['linked']==x['default_features']=='1' and
             x['locked_version']==ep['version' if x['binding']=='old' else 'reference_endpoint']
             and x['registry_pins']=='0' and not x['features'] for x in v),'metadata changed')
    draft=by_id(inputs['review.jsonl'])[CONTROL]
    rt=by_id(inputs['routing.csv'])[CONTROL]
    need(draft['approved'] is False and rt['legal_pair']=='not_run' and rt['distinct_control_count']=='1'
         and rt['overlap_count']=='0' and by_id(inputs['gates.csv'])[CONTROL]['g3_pair']=='control_disagreement',
         'assessment changed')
    runs=by_id(d['individual_runs'],'side')
    need(d['a_id']==CONTROL and d['decision']=='held' and d['profile']=='dev' and
         set(runs)=={'old','reference'},'normal check identity')
    for side,x in runs.items():
        need(x['archive_sha256']==ep['source_sha256' if side=='old' else 'reference_sha256'] and
             x['matched'] is (side=='reference'),'release pin mismatch')
        need([(p['stage'],p['exit_code']) for p in x['phases']]==
             [('metadata',0),('check',0),('miri',int(side=='old'))],'unexpected phase state')
        need(not any(k in x for k in ['view_sha256','test_sha256','control_sha256','borrow_model']),
             'additional evidence available')
    return dict(a_id=CONTROL,metadata_matched_views=3,old_views_with_suffix_only=1,profile='dev',
                old_stage_exits=[0,0,1],reference_stage_exits=[0,0,0],stage_order=['metadata','check','miri'],
                mappings_to_archived_clients_verified=0,confirmed_cause=None,decision='hold',new_run=False)


def cases(inputs, summary, builder, observed):
    need(summary['archive']['whole_file_hits']==0 and summary['jsonl']['prefix_unique']==6,
         'recheck historical classifications')
    need(len(builder)==4 and sum(int(t['matching_step_receipts']) for t in builder)==12 and
         sum(int(t['output_slots']) for t in builder)==24 and
         sum(int(t['nonempty_output_slots']) for t in builder)==14 and
         sum(int(t['not_in_prior_correction']) for t in builder)==12,'receipt coverage')
    need(observed['confirmed_cause'] is None and observed['old_stage_exits']==[0,0,1],
         'review changed observation')
    roster=by_id(inputs['input_manifest.jsonl'])
    gates=by_id(inputs['gates.csv'])
    for i in SUBJECTS:
        need(roster[i]['harness_project_count']==roster[i]['harness_rust_files']==0,
             'different initial package')
    rows=[]
    for i in SUBJECTS+[CONTROL]:
        need(gates[i]['decision']=='hold' and gates[i]['signoff']=='none','review updated')
        info=summary['missing_batches'].get(i,{})
        group=by_id(inputs['assignments.csv'])[i]['isolation_group']
        status='待复核' if i==BUILD else '阻塞'
        g1='原件未定位，保留原编号。'
        g2='未形成经审查的可见输入。'
        g3='端点发行摘要已核，缺原工程和可比目标记录。'
        g4='缺可核对的行为断言和独立正常回归。'
        g5='未核验候选工作树与实际加载代码。'
        if i in ('A-002','A-004'):
            need(info['historical_404']==3 and info['matching_source_batches']==0,i)
            finding=info['batch']+' 有 3 条历史不可用记录。输入绑定、技术审计和补丁的 3 个摘要均未命中整件或一级成员。'
            step='按该批次的输入绑定与技术审计摘要核对同一 ID 的历史原件，再核工程与两端记录。'
        elif i=='A-028':
            finding='B20261014-081 的完整后缀命中与 A-039 共用一个候选摘要。两份输入包把该摘要绑定到 A-111。'
            step='只接受本题身份与版本均能核对的原工程及独立入口，排除 A-111 的同名材料。'
        elif i=='A-039':
            finding='B20261014-082 的候选摘要属于 A-111。历史 6 个控制摘要均为空内容。'
            step='补本批次独有的非空证据及入口，分别核对 A-040、A-041 的独立任务边界。'
        elif i=='A-040':
            finding='B20261015-083 与 A-039、A-041 共享发行版本。7 个控制摘要均为空内容，63 份不同清单内本题记录一致，仍缺原件。'
            step='以本批次编号核对原目录和独立工程，需独立有效的合法控制与对应记录。'
        elif i=='A-041':
            finding='B20261015-084 所记前序清单摘要与 6 个不同文件的前 115 行原字节一致。7 个控制摘要均为空内容。'
            step='保留清单身份链，按本批次补工程字节与独立控制，另核三题的同源边界。'
            g1='前序记录链得到独立核对，未确认原工程或必过场景。'
        elif i==BUILD:
            finding='5 份历史输入包中本题的三项输入摘要一致。两种配置各有旧端和参考端，12 份步骤记录与 24 路输出均对上。'
            step='保留构建器来源，补历史原工程及实际消费者的源码绑定记录，另审独立正常回归。'
            g1='已确认构建器转存的输入身份，初版清单未包含原工程。'
            g3='两端各核 22 个发行文件摘要。每端 47 项依赖元组中 46 项相同，版本差异限于目标包。'
            g4='历史元数据明确未独立划分隐藏测试。'
            g5='构建器与前后摘要匹配，真实消费者未测试，候选补丁未验证。'
        else:
            finding='三个历史视图均能解析。新增正常对照的旧端只在解释执行阶段返回非零，回执未指明所用历史视图或借用模型。'
            step='补同一正常客户端、实际工程视图和配置的对应证明，分别审查合法契约与观察值，原因未明前单列。'
            g1='旧端两个视图中一个仅目录后缀相同，参考端一个视图。'
            g3='解析和检查均成功。两端解释执行结果不同，原因未确认。'
            g4='仅有脱敏状态，无法判定正常契约覆盖或回归独立性。'
        rows.append(dict(a_id=i,decision='hold',status=status,finding=finding,next_step=step,
                        g1=g1,g2=g2,g3=g3,g4=g4,g5=g5,g6='无正式批准记录。',isolation_group=group))
    return rows


def as_json(obj):
    return (json.dumps(obj,indent=2,sort_keys=True)+'\n').encode()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--materials',type=Path,default=ROOT/'Miragent-Recovered-All-Materials')
    p.add_argument('--private',type=Path,default=ROOT.parent/'Miragent-A120-private')
    p.add_argument('--full',action='store_true',help='require 19 original volumes and preexisting private recovery objects')
    p.add_argument('--write',action='store_true',help='only after --full, refresh the four local evidence tables')
    args=p.parse_args()
    need(not args.write or args.full,'only a full audit can write')
    static=data()
    if args.full:
        summary, members, packages, history=scan(args.materials,args.private,static)
        builder=builder_check(static,args.private,members,packages,history)
    else:
        summary=json.loads(checked(HERE/'snapshot.json',OUTPUT_PINS['snapshot.json']))
        builder=table(checked(HERE/'builder.csv',OUTPUT_PINS['builder.csv']))
    observation=static_control(static)
    rows=cases(static,summary,builder,observation)
    result={'snapshot.json':as_json(summary),'builder.csv':csv_bytes(builder),
            'observation.json':as_json(observation),'cases.csv':csv_bytes(rows)}
    for name,raw in result.items():
        need(name not in OUTPUT_PINS or digest(raw)==OUTPUT_PINS[name],'pinned evidence changed')
        output=HERE/name
        need(not output.is_symlink(),'indirect destination')
        if args.write:
            output.write_bytes(raw)
        need(output.read_bytes()==raw,'snapshot changed: '+name)
    print('Full original-volume check.' if args.full else 'Summary and public metadata check only.')
    print('8 records held, 0 new executions, 0 admissions.')


if __name__=='__main__':
    main()
