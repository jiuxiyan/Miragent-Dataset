"""P5.139. Rebuild one current-facing catalog without editing a historical admission row."""
from collections import Counter
from pathlib import Path
import tempfile
import sys

from .common import (ROOT, RW, REPAIR, RR, BASE, EVIDENCE, BEHAVIOR, SCORING, SPLIT, DELIVERY,
                     PARENT, Snapshot, check, csvbytes, ids, index, jsonlines, load, mark,
                     packed, parse, read, sha, verify_files)
from . import behavior, evidence, splits, suite, projection

sys.path.insert(0, str(REPAIR))
import score
import fr7

BASIS = {'compat_inline': '兼容配对', 'historical_record': '历史记录', 'controlled_receipt': '受控回执'}
REGRESSION = {'matched': '通过项相同', 'extended': '保留并扩展', 'empty': '空套件，另核客户端',
              'unregistered': '未登记套件，另核客户端', 'exact_stdout': '独立输出对照'}
SIX = ('input_manifest.jsonl', 'admitted.jsonl', 'formal.jsonl', 'freeze.jsonl', 'requirements.csv', 'status.jsonl')


def prefix_check(s):
    seal = load(RW / 'frozen90/seal.json')
    before = {}
    for name, h in seal['sha256'].items():
        frozen = read(RW / 'frozen90' / name)
        source = read(RR / name)
        if name == 'freeze.jsonl':
            source = b''.join(x for x in source.splitlines(True) if parse(x)['in_freeze'])
        elif name == 'requirements.csv':
            source = b''.join(x for x in source.splitlines(True)
                              if x.split(b',')[0].decode('utf-8-sig') in ['a_id', *s.a])
        check(sha(frozen) == h and source == frozen, 'P5.123 ' + name)
        before[name] = frozen
    before[SIX[0]] = b''.join(x for x in read(ROOT/'Miragent-A120'/SIX[0]).splitlines(True)
                              if parse(x)['a_id'] in s.a)
    check(len(before) == 5 and len(before[SIX[0]].splitlines()) == 90, 'frozen tables')
    pins = {name: sha(b) for name, b in before.items()}
    for n in range(128, 135):
        for name in before:
            raw = read(RW / ('P5.%d' % n) / name)
            check(raw.startswith(before[name]), 'changed prefix ' + str(n) + '/' + name)
            before[name] = raw
    return pins


def catalog(s):
    cases, summary, configurations, legacy = [], [], [], []
    units = splits.maps(s)
    held = ids(BEHAVIOR / 'heldout.jsonl')
    ordinary = ids(EVIDENCE / 'ordinary.jsonl')
    goals = ids(EVIDENCE / 'targets.jsonl', 'binding')
    mappings = ids(SCORING / 'contracts.jsonl')
    tasks = score.suite()
    by_id = index(tasks)
    active = score.fr7.PIN
    check(sorted(by_id) == s.all and score.ACTIVE == 'fr-7' and
          packed(dict(schema=score.fr.SCHEMA, suite=active, tasks=tasks)) == read(SCORING / 'suite.json'),
          'scorer mismatch')
    for i in s.all:
        record, unit, item, task = s.admitted[i], units[i], mappings[i], by_id[i]
        req = s.configs[i]
        origin = ('Miragent-A120' if i in s.a else 'Miragent-L62') + '/cases/' + i
        card = load(ROOT / origin / 'task.json')
        archive = origin + '/' + card['source_archive']
        check(item['active_contract'] == task['id'] and item['group'] == task['group']
              and item['input'] == task['input'] and card['crate'] == record['package']
              and card['vulnerable_version'] == record['original_version']
              and card['source_sha256'] == unit['archive'], 'delivery origin ' + i)
        basis, = {goals[r['binding']]['basis'] for r in req}
        # Historical releases have an actual version, but no per-run patch revision.
        revision = item['revision'] or record['reference_version']
        regression = ordinary[i]['result'] if i in s.l else 'exact_stdout'
        parts = len(held[i]['parts'])
        cases.append(dict(a_id=i, case_id=card['case_id'], package=card['crate'], version=card['vulnerable_version'],
                          archive=archive, archive_sha256=unit['archive'], original_tree=unit['tree'],
                          source_group=unit['source_unit'], crate_group=unit['crate_unit'], group=unit['group'],
                          optional_fold=unit['fold'], admitted_at=record['stage'], admission=item['archived_contract'],
                          contract=task['id'], input=item['input'], visible_sha256=unit['projection'],
                          evidence=basis, repair=record['repair']['kind'], reference=revision,
                          verified_tree=item['verified_tree'], consulted_tree=item['consulted_tree'],
                          goals=record['goals'], configurations=record['configurations'],
                          bindings=[r['binding'] for r in req], heldout=item['heldout'], subchecks=parts,
                          ordinary=regression, semantic_decision=held[i]['decision'],
                          flags=s.freeze[i]['flags'], in_freeze=True))
        summary.append(dict(编号=i, 包名=card['crate'], 原版=card['vulnerable_version'], 批次=record['stage'],
                            计分组=unit['group'], 同源单元=unit['source_unit'], 严格单元=unit['crate_unit'],
                            可选折=unit['fold'], 目标=record['goals'], 配置=record['configurations'],
                            证据=BASIS[basis], 参考类型='发行版' if record['repair']['kind']=='reference_release' else '维护修订',
                            实测参考=revision, 普通检查=REGRESSION[regression], 留出子项=parts,
                            留出核对=held[i]['decision'], 历史标记=' '.join(s.freeze[i]['flags'])))
        for r in req:
            g = goals[r['binding']]
            configurations.append(dict(r, contract=task['id'], revision=g['revision'] or '',
                                       candidate_evidence=g['candidate'] or '', basis=basis,
                                       slot=g['slot'], original_lock=g['lock'] or ''))
    for i, row in sorted(s.status.items()):
        legacy.append(dict(id=i, status=row['status'], primary=row['primary'] or '',
                           evidence=row['evidence'] or '', in_suite=int(i in by_id)))
    check(sum(x['goals'] for x in cases) == 172 and len(configurations) == 456 and
          len({x['contract'] for x in cases}) == 119 and len({x['group'] for x in cases}) == 111
          and sum(x['subchecks'] for x in cases) == 124, 'delivery scope')
    counts = dict(tasks=len(cases), groups=111, crates=len({x['package'] for x in cases}), goals=172,
                  target_bindings=456, semantic_bindings=119, semantic_components=124, required_slots=575,
                  source_units=107, crate_units=104, historical_cases=90, legacy_admitted=29)
    manifest = dict(release='P5.139', scorer=score.ACTIVE, schema=score.fr.SCHEMA, suite=active,
                    parent_commit=PARENT, counts=counts, receipt_basis=Counter(x['basis'] for x in configurations),
                    task_status=Counter(x['status'] for x in legacy), original_prefix_sha256=prefix_check(s),
                    admission={name: sha(read(BASE/name)) for name in SIX},
                    files=dict(tasks='tasks.jsonl', review='index.zh.csv', targets='requirements.csv',
                               semantic='heldout.jsonl', isolation='units.csv', legacy='legacy62.csv',
                               suite='suite.json', input_recipe='../P5.137/masks.jsonl',
                               input_source='../P5.134/input_manifest.jsonl',
                               receipt_index='../P5.135/receipts.csv', changes='../P5.135/revisions.jsonl',
                               supersessions='../P5.135/supersessions.jsonl'),
                    method_trials=0, method_repair_rate=None)
    return {'manifest.json': packed(manifest), 'tasks.jsonl': jsonlines(cases),
            'index.zh.csv': csvbytes(summary), 'legacy62.csv': csvbytes(legacy),
            'requirements.csv': csvbytes(configurations), 'heldout.jsonl': read(BEHAVIOR/'heldout.jsonl'),
            'units.csv': read(SPLIT/'units.csv'), 'suite.json': read(SCORING/'suite.json')}


def sums():
    paths = set()
    for directory in (EVIDENCE, BEHAVIOR, SCORING, SPLIT, DELIVERY, RW/'rw119'):
        paths.update(p for p in directory.iterdir() if p.is_file() and p.suffix in
                     {'.md', '.json', '.jsonl', '.csv', '.html', '.py'})
    for n in range(128, 135):
        paths.update(RW / ('P5.%d' % n) / name for name in (*SIX, 'receipts.zh.csv'))
    paths.update(REPAIR / name for name in ('score.py','fr_core.py','fr7.py','handoff.py','edit_core.py',
                                             'release_check.py','test_fr7.py','P5.88/suite.json',
                                             'P5.75/cases.csv','P5.75/receipts.csv'))
    paths.update([RW/'dataset.py', RR/'links.jsonl', RR/'receipts.jsonl', RW/'P5.127/SHA256SUMS'])
    return ''.join(sha(read(p)) + '  ' + p.relative_to(ROOT).as_posix() + '\n' for p in sorted(paths)).encode()


def verify(controlled=None, create=False):
    s = Snapshot()
    evidence.verify(s, controlled)
    behavior.verify(s, controlled)
    suite.verify(s, controlled)
    splits.verify(s)
    files = catalog(s)
    from .review import render
    files['index.html'] = render([parse(x) for x in files['tasks.jsonl'].splitlines()])
    verify_files(DELIVERY, files, create)
    verify_files(DELIVERY, {'SHA256SUMS': sums()}, create)
    stats = parse(files['manifest.json'])['counts']
    result = dict(verified=True, release='P5.139', scorer=score.ACTIVE, **stats,
                  byte_prefix_checks=35, controlled=False, model_runs=0)
    if controlled:
        from .replay import check_controls
        result.update(controlled=True, legacy_receipts=3063, decisions=46,
                      replay=check_controls(s, controlled.resolve()))
    return result


def export(destination, selected=None):
    """Write only pinned visible Rust files. No tests, manifests, diagnostics or answers."""
    requested = destination.expanduser()
    check(requested.name not in ('', '.', '..'), 'specify a new output directory')
    directory = requested.parent.resolve(strict=True) / requested.name
    check(directory.parent.is_dir() and directory.resolve() == directory and not directory.exists()
          and not directory.is_symlink() and ROOT not in directory.parents, 'use a new directory outside the checkout')
    tasks = index(score.suite())
    chosen = sorted(tasks) if selected is None else list(selected)
    check(chosen and len(set(chosen)) == len(chosen) and set(chosen) <= set(tasks), 'unknown or repeated ID')
    total = 0
    with tempfile.TemporaryDirectory(prefix='fr7-input-', dir=directory.parent) as tmp:
        out = Path(tmp) / 'inputs'
        for i in chosen:
            boundary, visible, _, _ = projection.project(fr7.masks(i))
            check(mark(boundary) == tasks[i]['input'], 'wrong projection ' + i)
            for name, data in visible.items():
                file = out / i / name
                file.parent.mkdir(parents=True, exist_ok=True)
                with file.open('xb') as stream:
                    stream.write(data)
                total += 1
            check(mark({n: sha(read(out / i / n)) for n in visible}) == boundary['content'], 'export readback ' + i)
        check(not directory.exists() and not directory.is_symlink(), 'destination exists')
        out.rename(directory)
    return dict(tasks=len(chosen), files=total, model_runs=0)
