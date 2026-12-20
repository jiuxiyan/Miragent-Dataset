"""Miragent Miri 409 正式评测集的离线核验。只读公开文件；不执行任何 Rust 代码。

公开核验覆盖：文件摘要、套件标识重算、成员与计数、方法输入摘要、绑定重算、导出回读。
持有受控目录时另核对：契约版本、判定状态、三轮回执完整性、隔离核查；深度核验另跑评分回归。
"""
import collections
import subprocess
import sys
import tempfile
from pathlib import Path

import build
import common
from common import COUNTS, check, digest, index, load, mark, records, sha, table


def public():
    here = common.HERE
    listed = {}
    for line in common.read(here / 'SHA256SUMS').decode('utf-8').splitlines():
        d, name = line.split('  ', 1)
        check(digest(d) and name not in listed and '/' not in name and name != 'SHA256SUMS', 'SHA256SUMS line')
        listed[name] = d
    expected = {p.name for p in build.published_files(here)} | set(build.SEALED) | {'isolation.json'}
    check(set(listed) == expected - {'SHA256SUMS'}, 'SHA256SUMS must cover every published file')
    check(all((here / name).is_file() for name in build.HANDWRITTEN), 'handwritten release file missing')
    for name, d in listed.items():
        check(sha(common.read(here / name)) == d, 'digest mismatch ' + name)
    manifest = load(here / 'manifest.json')
    check(set(manifest) == {'schema', 'generated_from_progress', 'suite', 'baseline', 'environment', 'counts', 'states',
                            'built_by_scope', 'accepted_by_scope', 'files'}, 'manifest fields')
    check(set(manifest['files']) == set(listed) - {'manifest.json'}, 'manifest file list')
    for name, d in manifest['files'].items():
        check(listed[name] == d, 'manifest digest ' + name)

    suite = load(here / 'suite.json')
    stored = suite.pop('suite')
    check(mark(suite) == stored == manifest['suite'], 'suite identity')
    tasks = index(records(here / 'tasks.jsonl'))
    queue_ids = {r['id'] for r in common.queue()}
    check(len(tasks) == COUNTS['tasks'] and set(tasks) == queue_ids, 'task membership')
    v1 = index(records(common.V1 / 'cases.jsonl'))
    variants = collections.defaultdict(list)
    for v in records(common.V1 / 'variants.jsonl'):
        if v['id'] in queue_ids:
            variants[v['id']].append(v)
    heldout = index(records(here / 'heldout.jsonl'))
    suite_tasks = index(suite['tasks'])
    total_ui = 0
    for i, t in tasks.items():
        c = v1[i]
        check(t['case_id'] == c['case_id'] and t['source_sha256'] == c['sha256'] and t['input_sha256'] == c['input_sha256']
              and t['source'] == 'Miragent-Miri/upstream/' + c['source'] and t['category'] == c['category'], 'identity ' + i)
        check(t['state'] in common.STATES, 'state ' + i)
        check([u['slot'] for u in t['ui']] == [i + '.' + (v['revision'] or 'default') for v in variants[i]]
              and [u['flags'] for u in t['ui']] == [v['flags'] for v in variants[i]], 'ui configurations ' + i)
        total_ui += len(t['ui'])
        st = suite_tasks[i]
        check(st['group'] == t['input_group'] and st['input'] == t['input_sha256'] and st['old'] == t['source_sha256']
              and st['state'] == t['state'] and st.get('scope') == t.get('scope') and st.get('contract') == t.get('contract')
              and st['editable'] == (t.get('editable') or [common.ENTRY]), 'suite task ' + i)
        want = [dict(binding=build.target_binding(t, u), kind='target', slot=u['slot']) for u in t['ui']]
        mature = t['state'] in ('calibrated', 'rebuilt', 'accepted')
        check((i in heldout) == mature, 'calibrated tasks must have a semantic record, others must not ' + i)
        if t.get('contract'):
            check(t.get('scope') in common.SCOPES and digest(t['reference']['sha256']), 'built task fields ' + i)
        if i in heldout:
            h = heldout[i]
            check(h['calibrated'] and h['scope'] == t['scope'] and h['entry'] == t['entry'], 'heldout row ' + i)
            check(h['binding'] == mark({k: v for k, v in h.items() if k != 'binding'}), 'heldout binding ' + i)
            check(all(type(p['tests']) is int and p['tests'] > 0 for p in h['inherited']) and h['keep']['profiles']
                  and type(h['keep']['tests']) is int and h['keep']['tests'] > 0, 'check counts ' + i)
            want.append(dict(binding=h['binding'], kind='semantic', slot='heldout'))
        check(st['requirements'] == want, 'requirements ' + i)
    check(total_ui == COUNTS['ui'] and len({t['input_group'] for t in tasks.values()}) == COUNTS['groups'], 'counts')
    reqs = table(common.HERE / 'requirements.csv')
    check(len(reqs) == COUNTS['ui'] + COUNTS['tasks'], 'requirement rows')
    bindings = {(r['id'], r['slot']): r['binding'] for r in reqs}
    check(len(bindings) == len(reqs), 'duplicate requirement slot')
    for i, st in suite_tasks.items():
        for req in st['requirements']:
            check(bindings[(i, req['slot'])] == req['binding'], 'requirement binding %s %s' % (i, req['slot']))
        check(any(req['slot'] == 'heldout' for req in st['requirements']) == (i in heldout), 'semantic requirement ' + i)
    units = table(common.HERE / 'units.csv')
    check(len(units) == COUNTS['groups'] and sorted(i for u in units for i in u['ids'].split('|')) == sorted(tasks), 'units')
    for u in units:
        check(all(tasks[i]['input_group'] == u['group'] for i in u['ids'].split('|')) and int(u['size']) == len(u['ids'].split('|')),
              'unit ' + u['group'])
    coverage = index(table(common.HERE / 'coverage.csv'))
    check(set(coverage) == {i for i, t in tasks.items() if t.get('contract')}, 'coverage rows')
    acceptance = load(common.HERE / 'acceptance.json')
    acc = index(acceptance['tasks'])
    check(set(acc) == {i for i, t in tasks.items() if t['state'] == 'accepted'} and acceptance['accepted'] == len(acc),
          'acceptance rows')
    check(acceptance['by_scope'] == manifest['accepted_by_scope'] and acceptance['by_state'] == manifest['states'],
          'acceptance counts')
    for i, a in acc.items():
        check(a['rounds'] == {r: 'calibrated' for r in build.FORMAL_ROUNDS} and all(a['comparisons'].values())
              and a['evidence']['intact'] and a['mutants']['detected'] == a['mutants']['total'] > 0
              and a['positive']['consistent'] and all(d['expected_met'] for d in a['drills'].values())
              and a['scope'] == tasks[i]['scope'] and a['contract'] == tasks[i]['contract'], 'acceptance evidence ' + i)
        if a['scope'] == 'direct':
            check(a['positive']['dual_end'] and a['positive']['runs'] >= 4, 'direct task needs both ends ' + i)
    reproduction = load(common.HERE / 'reproduction.json')
    check(reproduction['all_match'] and reproduction['compared'] == len(acc) == reproduction['accepted'], 'reproduction')
    progress = index(table(common.HERE / 'progress.zh.csv'))
    check(set(progress) == set(tasks) and all(progress[i]['state'] == tasks[i]['state'] for i in tasks), 'progress rows')
    isolation = load(common.HERE / 'isolation.json')
    check(isolation['passed'] is True and isolation['hits'] == 0, 'isolation record')
    with tempfile.TemporaryDirectory() as tmp:
        out = build.export(Path(tmp) / 'inputs')
        check(out['cases'] == COUNTS['tasks'] and digest(out['inventory_sha256']), 'export')
    return dict(files=len(listed), tasks=len(tasks), ui=total_ui, groups=len(units), requirements=len(reqs),
                calibrated=len(heldout), accepted=len(acc), suite=manifest['suite'])


def controlled(vault, legacy=None):
    """持有受控目录：契约版本、判定状态、回执完整性、隔离。"""
    vault = Path(vault)
    ledger = vault / 'formal-409'
    runs = ledger / 'runs'
    tasks = index(records(common.HERE / 'tasks.jsonl'))
    receipts = checked = 0
    in_flight = []
    for i, t in tasks.items():
        contract, version, verdict, _ = build.read_verdict(ledger / 'cases', ledger / 'verdicts', i)
        if contract is None:
            check(t['state'] == 'queued' and not t.get('contract'), 'unbuilt task must be queued ' + i)
            continue
        checked += 1
        if t['state'] != 'accepted' and (version != t['contract'] or (verdict and verdict['state'] != t['state'])):
            # 尚未验收的题可能正被作者改写或预检：建表与核对之间契约版本、判定状态都可以变化，不算发布错误；
            # 已验收的题照常严格核对（验收期间没有进程改写契约包）。
            in_flight.append(i)
            continue
        check(version == t['contract'], 'published contract version ' + i)
        if verdict is None:
            check(t['state'] == 'specified', 'task without a verdict for the current contract ' + i)
            continue
        check(verdict['state'] == t['state'], 'published state ' + i)
        for e in verdict['evidence']:
            raw = (runs / e['round'] / i / version[:12] / e['file']).read_bytes()
            check(sha(raw) == e['sha256'], 'receipt altered %s %s %s' % (i, e['round'], e['file']))
            receipts += 1
    isolation = build.check_isolation(common.HERE, vault, legacy)
    check(isolation['passed'], 'private content found in public files: %s'
          % [(h['kind'], h['task']) for h in isolation['hits']][:8])
    published = load(common.HERE / 'isolation.json')
    check(all(published[k] == isolation[k] for k in ('public_files', 'public_characters', 'private_statements',
                                                     'private_values', 'legacy_files')), 'isolation record is stale')
    return dict(contracts=checked, receipts=receipts, in_flight=sorted(in_flight), private_statements=isolation['private_statements'],
                private_values=isolation['private_values'], legacy_files=isolation['legacy_files'])


def regression(vault=None):
    """评分器回归测试。给出受控目录时另用评测端的回归存储做回读演练。返回 unittest 汇总行。"""
    cmd = [sys.executable, '-I', '-B', str(common.HERE / 'test_scoring.py')]
    if vault is not None:
        cmd += ['--vault', str(vault)]
    code = subprocess.run(cmd, capture_output=True, text=True)
    check(code.returncode == 0, 'scoring regression failed:\n' + code.stderr[-3000:])
    return [line for line in code.stderr.strip().splitlines() if line.strip()][-2:]


def run(controlled_root=None, deep=False, legacy=None):
    report = dict(public=public())
    if controlled_root is not None:
        report['controlled'] = controlled(controlled_root, legacy)
    if deep:
        report['regression'] = regression(controlled_root)
    return report
