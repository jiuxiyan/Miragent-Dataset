"""Miragent Miri 409 正式评测集的公开发布器（维护端使用）。

从受控目录只读契约与判定记录，按白名单投影出公开表。只读 JSON，不调用受控工具，不运行任何程序。
公开内容仅限：题号与来源摘要、UI 配置及参数、编辑范围、必须保留的接口、入口必须保留的调用、
语义检查的配置与观察标识（不含预期值、测试内容、参考源码、对照源码、日志与契约内的自由文本说明）
以及验收状态与计数。

用法（仓库根目录）：
    python3 -I -B evaluation/miri/dataset_409.py publish --controlled "$MIRI_VAULT" [--legacy "$PRIVATE_SUITE"]
"""
import collections
import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common
from common import (COUNTS, DRILL_ROLES, ENTRY, ENVIRONMENT, LICENSES, PLAN_COMMIT, QUEUE_SHA, REPLAY_BASELINE,
                    SCHEMA_SUITE, UPSTREAM, UPSTREAM_COMMIT, V1, check, csvbytes, digest, index, jsonlines, load, mark,
                    masked, packed, queue, read, records, sha)

RELEASE_SCHEMA = 'miragent-miri-409-release/1'
FORMAL_ROUNDS = ('r1', 'rebuild', 'sealed')
STATE_ORDER = ('queued', 'specified', 'paired', 'calibrated', 'rebuilt', 'accepted', 'blocked')
PUBLISHED_SUFFIXES = ('.json', '.jsonl', '.csv', '.html')
SEALED = ('manifest.json', 'SHA256SUMS')
HANDWRITTEN = ('common.py', 'build.py', 'scoring.py', 'verify.py', 'viewer.html.in', 'test_scoring.py', 'README.md',
               'PROTOCOL.zh.md')
RESHUFFLED = '契约版本已变更，待按当前版本重新评测与判定'


def canon(value):
    """发布前去掉 None 键，保证规范摘要稳定。"""
    if isinstance(value, dict):
        return {k: canon(v) for k, v in value.items() if v is not None}
    if isinstance(value, list):
        return [canon(v) for v in value]
    return value


def sources():
    """v1 的 409 题身份：来源路径、原始摘要、方法输入摘要与 UI 配置。"""
    cases = index(records(V1 / 'cases.jsonl'))
    selected = {r['id']: r for r in queue()}
    variants = collections.defaultdict(list)
    for v in records(V1 / 'variants.jsonl'):
        if v['id'] in selected:
            variants[v['id']].append(v)
    out = {}
    for i, row in selected.items():
        c = cases[i]
        check(c['status'] == 'semantic' and c['expected'] == 'ub', 'member ' + i)
        ui = [dict(slot=i + '.' + (v['revision'] or 'default'), revision=v['revision'] or 'default', flags=v['flags'])
              for v in variants[i]]
        out[i] = dict(id=i, case_id=c['case_id'], batch=row['batch'], input_group=row['input_group'], category=c['category'],
                      source='Miragent-Miri/upstream/' + c['source'], source_sha256=c['sha256'],
                      input_sha256=c['input_sha256'], ui=ui)
        check(sha(masked((UPSTREAM / c['source']).read_text(encoding='utf-8')).encode()) == c['input_sha256'], 'input digest ' + i)
    check(len(out) == COUNTS['tasks'] and sum(len(t['ui']) for t in out.values()) == COUNTS['ui']
          and len({t['input_group'] for t in out.values()}) == COUNTS['groups'], 'membership counts')
    return out


def mini_suite(ids):
    """由现行发布表取出指定题目的套件与语义记录，并重新计算套件标识。用于评分回归等小范围演练。
    小套件只含基线、环境、评分规则与锚点题的行，不含随建设进度变化的全局计数：
    锚点题的行不变，小套件的标识就不变。"""
    ids = sorted(set(ids))
    release = load(common.HERE / 'suite.json')
    stored = release.pop('suite')
    check(mark(release) == stored, 'suite identity')
    check(set(release) == {'schema', 'baseline', 'environment', 'counts', 'scoring', 'tasks'}, 'suite fields')
    mini = {key: release[key] for key in ('schema', 'baseline', 'environment', 'scoring')}
    mini['tasks'] = [t for t in release['tasks'] if t['id'] in ids]
    check([t['id'] for t in mini['tasks']] == ids, 'anchor task missing from the release')
    mini['suite'] = mark(mini)
    heldout = [h for h in records(common.HERE / 'heldout.jsonl') if h['id'] in ids]
    return mini, heldout


def contract_version(contract, folder):
    """契约版本：登记记录与全部被引用源码文件的内容摘要。与评测端的口径相同。"""
    files = {'contract.json': sha((folder / 'contract.json').read_bytes())}
    for key in ('reference', 'inherited', 'keep'):
        files[contract[key]['file']] = sha((folder / contract[key]['file']).read_bytes())
    for role in DRILL_ROLES:
        for item in (contract['drills'].get(role) or []):
            files[item['file']] = sha((folder / item['file']).read_bytes())
    return mark(files)


PRIVATE_WORDS = re.compile(r'测试|检查|守卫|继承|保持|观察|断言|评测|参考|test|keep|heldout|guard|inherited', re.I)


def visible_location(location, path):
    """接口的位置说明是会原样交给方法端的自由文本：出现描述隐藏测试或评测器的措辞即拒绝发布。"""
    check(not PRIVATE_WORDS.search(str(location or '')), 'interface location mentions private checks: %s' % path)
    return location


def projection(contract, folder, strict=True):
    """契约的公开投影。白名单之外的字段一律不发布；契约内的说明文字不发布。
    strict 为假（尚未验收的契约包，可能仍在作者手里修改）时，接口位置说明一律不发布，也不因它报错。"""
    keep = contract.get('keep') or {}
    inherited = contract.get('inherited') or {}
    reference = contract.get('reference') or {}
    return dict(
        scope=contract.get('scope', 'direct'), dual_end=contract.get('dual_end', True),
        # 语义检查（继承检查与保持项）由哪种测试框架驱动：libtest（默认）或进程内运行器 in-crate（见 tools/CHANGELOG.md）
        semantic_harness=contract.get('semantic_harness', 'libtest'),
        editable=list(contract.get('editable') or [ENTRY]),
        preserved_interface=[dict(path=p.get('path'), signature=p.get('signature'),
                                  location=visible_location(p.get('location'), p.get('path') or '') if strict else None)
                             for p in contract.get('preserved_interface') or []],
        entry=dict(calls=list(contract.get('entry_calls') or []), calls_any=[list(g) for g in contract.get('entry_calls_any') or []],
                   helpers=list(contract.get('entry_helpers') or [])),
        reference=dict(lineage=reference.get('lineage'), sha256=sha((folder / reference['file']).read_bytes())),
        inherited=[dict(profile=p['name'], flags=list(p['flags']), tests=inherited.get('test_count'))
                   for p in inherited.get('profiles') or []],
        keep=dict(profiles=list(keep.get('profiles') or []),
                  observations=[dict(id=o.get('id'), behavior_class=o.get('behavior_class')) for o in keep.get('observations') or []]),
        ui_to_checks={k: dict(inherited=list(v.get('inherited') or []), keep=list(v.get('keep') or []))
                      for k, v in (contract.get('ui_to_checks') or {}).items()},
        drills={role: [dict(kind=x.get('kind'), expected_rejection=list(x.get('expected_rejection') or []))
                       for x in (v if isinstance(v, list) else [v])]
                for role, v in (contract.get('drills') or {}).items() if role in DRILL_ROLES},
        origin=contract.get('origin'))


def heldout_record(ident, proj, keep_tests):
    """题级语义记录：配置、入口要求与观察标识。binding 覆盖全部语义内容。"""
    record = dict(id=ident, scope=proj['scope'], dual_end=proj['dual_end'], entry=proj['entry'], inherited=proj['inherited'],
                  keep=dict(profiles=proj['keep']['profiles'], tests=keep_tests, observations=proj['keep']['observations']),
                  calibrated=True)
    record['binding'] = mark(record)
    return record


def target_binding(task, slot):
    return mark(dict(kind='target', id=task['id'], slot=slot['slot'], revision=slot['revision'], flags=slot['flags'],
                     source_sha256=task['source_sha256'], input_sha256=task['input_sha256']))


def read_verdict(cases_dir, verdict_dir, ident):
    """按当前契约文件重算契约版本，并读取该版本的判定记录。返回 (契约, 版本, 判定或 None, 参考测试数)。"""
    folder = cases_dir / ident
    path = folder / 'contract.json'
    if not path.is_file():
        return None, None, None, None
    try:
        contract = common.parse(path.read_bytes())
        version = contract_version(contract, folder)
        keep_tests = len(re.findall(r'#\[test\]', (folder / contract['keep']['file']).read_text(encoding='utf-8')))
        check(keep_tests > 0, 'keep.rs has no test')
    except (ValueError, KeyError, TypeError, OSError):
        return None, None, None, None          # 登记不完整或引用文件缺失的契约包尚未建立，不发布
    verdict = None
    path = verdict_dir / ident / (version[:12] + '.json')
    if path.is_file():
        verdict = common.parse(path.read_bytes())
        check(verdict.get('contract_version') == version, 'verdict is for another contract version ' + ident)
    return contract, version, verdict, keep_tests


def collect(vault, legacy=None):
    """生成全部公开发布文件（isolation.json、manifest.json、SHA256SUMS 由 seal 收尾）。"""
    tasks = sources()
    ledger = Path(vault) / 'formal-409'
    cases_dir, verdict_dir = ledger / 'cases', ledger / 'verdicts'
    out_tasks, heldout, requirements, coverage, acceptance, progress = [], [], [], [], [], []
    states, scopes, accepted_scopes = collections.Counter(), collections.Counter(), collections.Counter()
    evidence_total = collections.Counter()
    for ident in sorted(tasks):
        task = tasks[ident]
        row = dict(task)
        contract, version, verdict, keep_tests = read_verdict(cases_dir, verdict_dir, ident)
        if contract is None:
            state, proj, stage, following = 'queued', None, '', '建立契约包'
        else:
            proj = projection(contract, cases_dir / ident, strict=verdict is not None and verdict['state'] == 'accepted')
            stage = (verdict['rounds']['r1'].get('stage') if verdict else '') or ''
            state = verdict['state'] if verdict else 'specified'
            following = verdict['next'] if verdict else RESHUFFLED
            r1 = verdict['rounds']['r1'] if verdict else {}
            # 只有已验收题的结论依赖回执与当前契约包的绑定；作者仍在修改的包，其 r1 回执属于更早的契约版本，保持项测试数可以不同
            if state == 'accepted' and r1.get('stat') and r1['stat'].get('keep_tests') not in (None, keep_tests):
                raise ValueError('keep test count disagrees with the verdict for ' + ident)
            row.update(scope=proj['scope'], editable=proj['editable'], preserved_interface=proj['preserved_interface'],
                       entry=proj['entry'], reference=proj['reference'], contract=version,
                       checks=[s['slot'] for s in task['ui']] + ['heldout'])
            scopes[proj['scope']] += 1
            coverage.append(dict(id=ident, batch=task['batch'], category=task['category'], scope=proj['scope'],
                                 dual_end='是' if proj['dual_end'] else '否（原版只有非法路径）', ui=len(task['ui']),
                                 inherited='|'.join(p['profile'] for p in proj['inherited']),
                                 keep='|'.join(proj['keep']['profiles']), observations=len(proj['keep']['observations']),
                                 keep_tests=keep_tests, state=state,
                                 ui_to_checks='; '.join('%s→旧:%s 新:%s' % (k, ','.join(v['inherited']), ','.join(v['keep']) or '无')
                                                        for k, v in sorted(proj['ui_to_checks'].items()))))
            if r1.get('state') == 'calibrated':
                heldout.append(heldout_record(ident, proj, keep_tests))
            if state == 'accepted':
                acceptance.append(acceptance_row(ident, task, proj, version, verdict, keep_tests))
                accepted_scopes[proj['scope']] += 1
                for r in FORMAL_ROUNDS:
                    evidence_total[r] += sum(1 for e in verdict['evidence'] if e['round'] == r)
        states[state] += 1
        row['state'] = state
        progress.append(dict(id=ident, batch=task['batch'], input_group=task['input_group'], category=task['category'],
                             ui=len(task['ui']), state=state, scope=row.get('scope'), stage=stage, next=following,
                             contract=version))
        out_tasks.append(canon(row))
    held = index(heldout)
    requirements, suite_tasks = requirement_tables(out_tasks, tasks, held)
    suite = suite_record(suite_tasks, list(held.values()), states)
    units = unit_table(out_tasks)
    env = load(ENVIRONMENT)
    stamp = ''
    path = ledger / 'progress.jsonl'
    if not path.is_file():
        path = ledger / 'ledger/progress.jsonl'
    if path.is_file():
        stamps = [json.loads(line)['ts'] for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]
        stamp = max(stamps) if stamps else ''
    rows = viewer_rows(out_tasks, held)
    documents_out = documents(out_tasks, progress, acceptance, states, scopes, stamp)
    index_rows = [dict(zip(('id', 'case_id', 'category', 'batch', 'input_group', 'ui', 'scope', 'state', 'checks', 'dual_end',
                            'source'), r)) for r in rows]
    public = {'tasks.jsonl': jsonlines(out_tasks), 'heldout.jsonl': jsonlines(heldout), 'suite.json': packed(suite),
              'requirements.csv': csvbytes(requirements), 'units.csv': csvbytes(units), 'coverage.csv': csvbytes(coverage),
              'acceptance.json': packed(dict(schema=RELEASE_SCHEMA, accepted=len(acceptance), by_scope=dict(accepted_scopes),
                                             by_state=dict(states), tasks=acceptance)),
              'reproduction.json': packed(reproduction_record(env, acceptance, evidence_total)),
              'progress.zh.csv': csvbytes(progress, header=list(progress[0])),
              'index.zh.csv': csvbytes(index_rows, header=list(index_rows[0])),
              'index.html': viewer_page(rows, suite['suite'])}
    public.update(documents_out)
    meta = dict(stamp=stamp, suite=suite['suite'], baseline=suite['baseline'], counts=suite['counts'], states=dict(states),
                scopes=dict(scopes), accepted_scopes=dict(accepted_scopes),
                environment=dict(toolchain=env['toolchain'], rustc=env['rustc'].splitlines()[0], miri=env['miri'],
                                 host=env['host'], upstream=UPSTREAM_COMMIT, environment_sha256=sha(read(ENVIRONMENT))))
    return public, meta


def acceptance_row(ident, task, proj, version, verdict, keep_tests):
    r1 = verdict['rounds']['r1']
    return dict(
        id=ident, scope=proj['scope'], contract=version, origin=proj['origin'], reference=proj['reference'],
        semantic_harness=proj.get('semantic_harness', 'libtest'),
        rounds={r: verdict['rounds'][r]['state'] for r in FORMAL_ROUNDS},
        comparisons={k: v['ok'] for k, v in verdict['comparisons'].items()},
        evidence=dict(receipts=len(verdict['evidence']), intact=verdict['evidence_intact'],
                      by_round={r: sum(1 for e in verdict['evidence'] if e['round'] == r) for r in FORMAL_ROUNDS}),
        positive=dict(runs=r1['positive']['runs'], consistent=r1['positive']['consistent'], dual_end=r1['positive']['dual_end']),
        mutants=dict(detected=r1['mutants']['detected'], total=r1['mutants']['total']),
        inherited_profiles=len(proj['inherited']), inherited_tests=sum(p['tests'] for p in proj['inherited']),
        keep_tests=keep_tests, observations=len(proj['keep']['observations']),
        drills={k: dict(passed=v['passed'], labels=v['labels'], expected_met=v['expected_met']) for k, v in r1['drills'].items()},
        drill_kinds=proj['drills'])


def requirement_tables(out_tasks, tasks, held):
    requirements, suite_tasks = [], []
    for row in out_tasks:
        reqs = []
        for slot in tasks[row['id']]['ui']:
            binding = target_binding(row, slot)
            reqs.append(dict(binding=binding, kind='target', slot=slot['slot']))
            requirements.append(dict(id=row['id'], batch=row['batch'], input_group=row['input_group'], ui=slot['slot'],
                                     revision=slot['revision'], flags=' '.join(slot['flags']), kind='target', slot=slot['slot'],
                                     binding=binding, contract=row.get('contract'), state=row['state']))
        if row['id'] in held:
            reqs.append(dict(binding=held[row['id']]['binding'], kind='semantic', slot='heldout'))
        requirements.append(dict(id=row['id'], batch=row['batch'], input_group=row['input_group'], ui='', revision='', flags='',
                                 kind='semantic', slot='heldout',
                                 binding=held[row['id']]['binding'] if row['id'] in held else None,
                                 contract=row.get('contract'), state=row['state']))
        suite_tasks.append(dict(id=row['id'], group=row['input_group'], contract=row.get('contract'), input=row['input_sha256'],
                                old=row['source_sha256'], reference=(row.get('reference') or {}).get('sha256'),
                                scope=row.get('scope'), state=row['state'], editable=row.get('editable') or [ENTRY],
                                requirements=reqs))
    check(len(requirements) == COUNTS['ui'] + COUNTS['tasks'], 'requirement rows')
    return requirements, suite_tasks


def suite_record(suite_tasks, held, states):
    suite = dict(schema=SCHEMA_SUITE,
                 baseline=dict(plan_commit=PLAN_COMMIT, queue_sha256=QUEUE_SHA, upstream=UPSTREAM_COMMIT,
                               replay_baseline=REPLAY_BASELINE),
                 environment=load(ENVIRONMENT),
                 counts=dict(COUNTS, calibrated_inherited_profiles=sum(len(h['inherited']) for h in held),
                             calibrated_keep_observations=sum(len(h['keep']['observations']) for h in held),
                             calibrated=len(held), accepted=states['accepted']),
                 scoring=dict(rule='all_of', denominator=COUNTS['tasks'],
                              group_macro='mean of per-group task pass rates over input groups',
                              unresolved_dominates=True, rates_null_if_unresolved=True,
                              no_patch='failed', method_timeout='failed', missing='not_run'),
                 tasks=suite_tasks)
    suite['suite'] = mark(suite)
    return suite


def unit_table(out_tasks):
    rows = index(out_tasks)
    groups = collections.defaultdict(list)
    for row in out_tasks:
        groups[row['input_group']].append(row['id'])
    units = [dict(group=g, ids='|'.join(sorted(ids)), size=len(ids),
                  batch='|'.join(sorted({rows[i]['batch'] for i in ids})),
                  scopes='|'.join(sorted({rows[i].get('scope') or '未建' for i in ids})),
                  states='|'.join(sorted({rows[i]['state'] for i in ids}))) for g, ids in sorted(groups.items())]
    check(len(units) == COUNTS['groups'], 'unit rows')
    return units


def reproduction_record(env, acceptance, evidence_total):
    return dict(schema=RELEASE_SCHEMA, sealed_round='sealed', sandbox='sandbox-exec (deny network*)',
                toolchain=env['toolchain'], accepted=len(acceptance),
                compared=sum(1 for a in acceptance if a['comparisons'].get('sealed')),
                sealed_receipts=evidence_total['sealed'], r1_receipts=evidence_total['r1'],
                rebuild_receipts=evidence_total['rebuild'],
                all_match=all(a['comparisons'].get('sealed') and a['comparisons'].get('rebuild') for a in acceptance),
                tasks=[dict(id=a['id'], r1=a['rounds']['r1'], rebuild=a['rounds']['rebuild'], sealed=a['rounds']['sealed'],
                            rebuild_match=a['comparisons'].get('rebuild'), sealed_match=a['comparisons'].get('sealed'),
                            receipts=a['evidence']['by_round']) for a in acceptance])


def documents(out_tasks, progress, acceptance, states, scopes, stamp):
    """公开进度文档：只含状态、计数、批次与下一步，不含任何私有内容。"""
    rows = index(out_tasks)
    accepted = [a['id'] for a in acceptance]
    lines = ['# Miragent Miri 409 题正式评测集 · 建设进度', '',
             '数据来源：评测端回执回读（受控台账最后更新 %s）。本文件只含状态与计数。' % (stamp or '尚无记录'), '',
             '## 当前计数', '', '| 状态 | 题数 |', '|---|---:|']
    lines += ['| %s | %d |' % (s, states[s]) for s in STATE_ORDER if states[s]]
    lines += ['', '## 按覆盖范围', '', '| 范围 | 已建立契约包 | 含义 |', '|---|---:|---|',
              '| direct | %d | 保持项直接观察候选实现的行为；原版与参考双端正对照，逐观察替换错误值 |' % scopes['direct'],
              '| structural | %d | 内联复现程序，原版只有非法路径；入口守卫 + 官方目标运行时 Miri 检查 + 入口完成性 |'
              % scopes['structural'],
              '| 未建立 | %d | 尚无契约包 |' % (COUNTS['tasks'] - scopes['direct'] - scopes['structural']), '',
              '## 已正式验收的题目', '']
    lines += ['- %s' % i for i in accepted] or ['（尚无）']
    lines += ['', '## 分批次状态', '',
              '| 批次 | 题数 | queued | specified | paired | calibrated | rebuilt | accepted | blocked |',
              '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for b in sorted({r['batch'] for r in out_tasks}):
        counts = collections.Counter(rows[i]['state'] for i in rows if rows[i]['batch'] == b)
        lines.append('| %s | %d | %s |' % (b, sum(counts.values()), ' | '.join(str(counts[s]) for s in STATE_ORDER)))
    nxt = sorted((p for p in progress if p['state'] != 'accepted'), key=lambda p: (p['batch'], p['id']))
    lines += ['', '## 下一步', '']
    lines += ['- %s（%s，%s）：%s' % (p['id'], p['batch'], p['state'], p['next']) for p in nxt[:20]] or ['全部题目已验收。']
    if len(nxt) > 20:
        lines.append('- 其余 %d 题见 progress.zh.csv。' % (len(nxt) - 20))
    lines += ['', '逐题状态见 progress.zh.csv；验收证据计数见 acceptance.json；封装复跑见 reproduction.json。', '']
    next_lines = ['# formal-409 · 下一步', '',
                  '逐题状态以 progress.zh.csv 为准；本文件只列前 12 道未验收的题。', '',
                  '## 下一步', ''] + ['- %s（%s，%s）：%s' % (p['id'], p['batch'], p['state'], p['next']) for p in nxt[:12]]
    if len(nxt) > 12:
        next_lines.append('- 其余 %d 题见 progress.zh.csv。' % (len(nxt) - 12))
    if not nxt:
        next_lines.append('- 全部题目已验收。')
    return {'PROGRESS.md': '\n'.join(lines).encode('utf-8'),
            'NEXT.md': ('\n'.join(next_lines) + '\n').encode('utf-8')}


def viewer_rows(out_tasks, held):
    rows = []
    for t in out_tasks:
        h = held.get(t['id'])
        rows.append([t['id'], t['case_id'], t['category'], t['batch'], t['input_group'], ' '.join(s['slot'] for s in t['ui']),
                     t.get('scope') or '未建', t['state'],
                     ('%d 旧配置 / %d 测试 / %d 观察' % (len(h['inherited']), sum(p['tests'] for p in h['inherited']),
                                                    len(h['keep']['observations']))) if h else '—',
                     '是' if h and h['dual_end'] else ('否' if h else '—'), t['source']])
    return rows


def viewer_page(rows, suite_id):
    template = (Path(__file__).resolve().parent / 'viewer.html.in').read_text(encoding='utf-8')
    check(all(template.count('@@' + name + '@@') == 1 for name in ('ROWS', 'MANIFEST', 'UPSTREAM'))
          and [m[:4] for m in __import__('re').findall(r'@@', template)] and template.count('@@') == 6,
          'viewer template')
    payload = json.dumps(rows, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')
    return (template.replace('@@ROWS@@', payload).replace('@@MANIFEST@@', suite_id[:12])
            .replace('@@UPSTREAM@@', UPSTREAM_COMMIT)).encode('utf-8')


def write(directory, public):
    """写入发布文件。formal-409 是由受控证据派生的现行表，每次发布整体重算并由 Git 历史保留各版本；
    不触碰 v1、replay 与 plan-409。"""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    for path in directory.iterdir():
        check(path.is_file() and (path.name in set(public) | set(HANDWRITTEN) | set(SEALED) | {'isolation.json'}),
              'unexpected file in release directory: ' + path.name)
    for name, raw in public.items():
        (directory / name).write_bytes(raw)
        check((directory / name).read_bytes() == raw, 'write mismatch ' + name)


def published_files(directory):
    """参与摘要与隔离核查的发布文件：数据表与两份进度文档。
    不含三份收尾文件（isolation.json、manifest.json、SHA256SUMS），它们由 seal 在最后生成。"""
    return sorted(p for p in Path(directory).iterdir()
                  if p.is_file() and p.name not in SEALED + ('isolation.json',)
                  and (p.suffix in PUBLISHED_SUFFIXES or p.name in ('PROGRESS.md', 'NEXT.md')))


def seal(directory, meta, vault, legacy=None):
    """发布收尾：对落盘的公开文件做隔离核查，再写 isolation.json、manifest.json 与 SHA256SUMS。"""
    isolation = check_isolation(directory, vault, legacy)
    if not isolation['passed']:
        raise ValueError('private content found in public files (not written anywhere): %s'
                         % json.dumps(isolation['hits'], ensure_ascii=False))
    directory = Path(directory)
    record = packed(dict({k: v for k, v in isolation.items() if k not in ('hits', 'passed')}, schema=RELEASE_SCHEMA,
                         hits=0, passed=True))
    files = {p.name: sha(p.read_bytes()) for p in published_files(directory)}
    files['isolation.json'] = sha(record)
    manifest = packed(dict(schema=RELEASE_SCHEMA, generated_from_progress=meta['stamp'], suite=meta['suite'],
                           baseline=meta['baseline'], environment=meta['environment'], counts=meta['counts'],
                           states=meta['states'], built_by_scope=meta['scopes'], accepted_by_scope=meta['accepted_scopes'],
                           files=files))
    (directory / 'isolation.json').write_bytes(record)
    (directory / 'manifest.json').write_bytes(manifest)
    files['manifest.json'] = sha(manifest)
    (directory / 'SHA256SUMS').write_bytes(''.join('%s  %s\n' % (d, k) for k, d in sorted(files.items())).encode())
    return {k: v for k, v in isolation.items() if k != 'hits'}


# 原题里的 static 项（变量声明）；只用于去注释源码，注释与字符串里的同形文本不算
STATIC_ITEM = re.compile(r'^\s*(?:pub(?:\([^)]*\))?\s+)?static\s+(?:mut\s+)?[A-Za-z_]\w*\s*:', re.M)
# 原题里有意不释放分配的写法；只用于去注释源码
LEAKING = re.compile(r'Box::leak\(|\s\.\s*leak\(|mem::forget\(|(?<![\w:])forget\(|into_raw\(|ManuallyDrop')


def export(destination, chosen=None):
    """导出方法输入：去注释源码、辅助模块、许可、可见约束与清单。输出必须是仓库外的新目录。"""
    out = Path(destination)
    target = out.resolve()
    check(not out.is_symlink() and target != common.ROOT and common.ROOT not in target.parents and not target.exists()
          and target.parent.is_dir(), 'export needs a new directory outside the checkout')
    published = {t['id']: t for t in records(common.HERE / 'tasks.jsonl')}
    files, inputs = {}, []
    for name, expected in LICENSES.items():          # 与 v1 相同：许可文件按 git blob 摘要钉住
        data = read(UPSTREAM / name)
        check(hashlib.sha1(b'blob %d\0' % len(data) + data).hexdigest() == expected, 'license digest ' + name)
        files[name] = data
    for src in sorted(sources().values(), key=lambda t: t['id']):
        ident = src['id']
        if chosen and ident not in chosen:
            continue
        check(ident in published, 'task not published: ' + ident)
        task = published[ident]
        text = (common.ROOT / src['source']).read_text(encoding='utf-8')
        entry, support = 'src/main.rs', bool(re.search(r'^mod utils;', text, re.M))
        if support:
            match = re.search(r'#\[path = "((?:\.\./)+)utils/mod.rs"\]', text)
            check(match is not None, ident)
            entry = 'src/' + 'nested/' * (match[1].count('../') - 1) + 'main.rs'
            for name in common.SUPPORT:
                files[ident + '/utils/' + name] = read(UPSTREAM / 'tests/utils' / name)
        files[ident + '/' + entry] = masked(text).encode('utf-8')
        check(sha(files[ident + '/' + entry]) == src['input_sha256'], 'export digest ' + ident)
        # 原题带 static 状态时，隐藏检查在同一进程里多次调用 main 的结果才随上一次调用而变；原题有意不释放分配时，
        # 隐藏检查在进程结束时报泄漏。这两点都必须对方法端可见
        code = masked(text)
        static_state = STATIC_ITEM.search(code) is not None
        leak_prone = LEAKING.search(code) is not None
        files[ident + '/REQUIREMENTS.md'] = requirements_text(task, static_state, leak_prone).encode('utf-8')
        inputs.append(dict(id=ident, entry=ident + '/' + entry, edition='2021', sha256=src['input_sha256'],
                           constraints=sha(files[ident + '/REQUIREMENTS.md'])))
    check(inputs, 'empty selection')
    files['inputs.jsonl'] = jsonlines(inputs)
    target.mkdir(mode=0o700)
    for name, payload in sorted(files.items()):
        dest = target / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open('xb') as f:
            f.write(payload)
        check(dest.read_bytes() == payload, 'export mismatch ' + name)
    return dict(cases=len(inputs), directory=str(target), files=len(files), inventory_sha256=sha(files['inputs.jsonl']))


def shown(item):
    """入口约束一项的方法可读写法：路径写成调用并列出同样认可的写法，运算符、类型转换、方法调用、下标表达式、类型记号、变体模式、解引用、下标写入与按名字取位置写法写成自然语言。"""
    if item == 'infix:as':
        return '类型转换 `x as T`（如 `f as u32`、`p as *const u8`；`use a::b as c` 的改名不算）'
    if item.startswith('infix:as:*'):
        return '类型转换 `x as *const T` 或 `x as *mut T`（裸指针类型；`use a::b as c` 的改名不算）'
    if item.startswith('infix:as:'):
        name = item[len('infix:as:'):]
        return '类型转换 `x as T`，T 以 `%s` 开头（如 `f as %s`；`use a::b as c` 的改名不算）' % (name, name)
    if item.startswith('infix:'):
        return '中缀运算符 `%s`（含复合赋值）' % item[len('infix:'):]
    if item.startswith('method:'):
        return '方法调用 `.%s(..)`' % item[len('method:'):]
    if item.startswith('index:'):
        name = item[len('index:'):]
        return '下标表达式 `%s[i]`（对变量 `%s` 按下标取值，如 `let x = %s[3];`、`if %s[i] == 2`；取子切片 `%s[a..b]`、赋值 `%s[i] = v` 与字段访问不算）' % ((name,) * 6)
    if item.startswith('type:'):
        name = item[len('type:'):]
        if name == 'fn':
            return '函数指针类型 `fn(..)`（`main` 里仍要写出该类型，如 `let f: fn() = ..`、`x as fn()`）'
        return '类型 `%s`（`main` 里仍要写出以它开头的类型，如类型标注 `x: %s<..>`、转换目标 `x as %s<..>`）' % (name, name, name)
    if item.startswith('pattern:'):
        path = item[len('pattern:'):]
        return '模式 `%s(..)`（在 `match`、`let` 等处仍写出该变体的模式，如 `%s(_) => ..`、`%s { .. }`；写成调用形式也算）' % (path, path, path)
    if item == 'deref:':
        return '解引用 `*p`'
    if item == 'deref-store:':
        return '经指针写入 `*p = v`（含 `*p += v` 等复合赋值）'
    if item == 'index-store:':
        return '经下标写入 `buf[i] = v`（含 `v[i] += 1` 等复合赋值）'
    if item.startswith('place:'):
        name = item[len('place:'):]
        return '以名字 `%s` 取值或取地址（如 `let x = &%s;`、`assert_eq!(%s, ..)`、`addr_of!(%s)`、作实参；只定义不使用不算）' % (name, name, name, name)
    if item == 'deref-ref:':
        return '由解引用建立共享引用 `&*p`（经裸指针 / 引用解引用出位置再取共享引用，如 `let r = &*p;`）'
    if item == 'deref-ref-mut:':
        return '由解引用建立可变引用 `&mut *p`（经裸指针 / 引用解引用出位置再取可变引用，如 `let r = &mut *p;`）'
    if item == 'deref-load:':
        return '经指针读取值 `*p`（如 `let v = *p;`；不含写入 `*p = v` 与取位置 `&*p`）'
    if item.startswith('become:'):
        return '尾调用 `become %s(..)`（改成普通调用不算）' % item[len('become:'):]
    if '::' in item:
        return '调用 `%s`（写 `%s(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `%s(..)`）' % (
            item, item, item.rsplit('::', 1)[1])
    return '调用 `%s`（`%s(..)`、`.%s(..)`，带尖括号的限定写法亦可）' % (item, item, item)


def requirements_text(task, static_state=False, leak_prone=False):
    """方法可见的任务约束：编辑范围、必须保留的接口、入口必须保留的调用；原题带 static 状态时注明评测会多次调用 main，
    原题有意不释放分配时注明隐藏检查报泄漏。不含功能描述与任何检测细节。"""
    editable = task.get('editable') or [ENTRY]
    lines = ['# %s · 任务约束' % task['id'], '', '- 只允许修改 `%s`。' % editable[0]]
    if task.get('preserved_interface'):
        lines.append('- 必须保留以下接口（签名取自题面）：')
        for p in task['preserved_interface']:
            lines.append('  - `%s`：%s（%s）' % (p.get('path'), p.get('signature'), p.get('location') or '原题位置'))
    else:
        lines.append('- 本题没有必须保留的具名接口。')
    rule = task.get('entry') or {}
    if rule.get('calls') or rule.get('calls_any'):
        lines.append('- 修复后的 `main` 仍须完成核心操作：')
        lines += ['  - 必须：%s' % shown(c) for c in rule.get('calls') or []]
        lines += ['  - 至少其一：%s' % '、'.join(shown(x) for x in g) for g in rule.get('calls_any') or []]
        if rule.get('helpers'):
            lines.append('  - 可以经由 %s 间接完成' % '、'.join('`%s`' % h for h in rule['helpers']))
    lines += ['', '评测使用固定的 Miri 工具链在全部官方配置下运行修复后的程序，并执行隐藏的语义一致性检查。',
              '修复后的 `main` 必须正常返回（不 panic、不中止）：只消除未定义行为报告、却让 `main` 以 panic 结束的修复不算通过。',
              '仅消除未定义行为报告不构成修复：程序必须保留原有功能，`main` 不得被清空或绕过核心操作。']
    if static_state:
        lines.append('评测会在同一进程内多次调用 `main`：原题的 `static` 变量在调用之间保留其值，'
                     '修复后的程序在连续调用下同样不得出现未定义行为。')
    if leak_prone:
        lines.append('修复后的程序不得留下未释放的堆分配：隐藏检查在进程结束时报泄漏，'
                     '原题里有意不释放的写法（如 `Box::leak`、`mem::forget`）需要改成不泄漏的写法。')
    lines.append('')
    return '\n'.join(lines)


def fragments_of(text):
    """私有源码的规范化片段：按语句切分并去掉全部空白，保留长度足够的片段。"""
    out = set()
    for part in text.replace('{', ';').replace('}', ';').split(';'):
        norm = ''.join(part.split())
        if len(norm) >= 24:
            out.add(norm)
    return out


def check_isolation(directory, vault, legacy=None):
    """隔离核查：受控端私有源码的语句与登记的预期值、错误值不得出现在任何公开发布文件或公开代码中。

    片段取自私有源码的语句（去空白后不少于 24 字符）。原题上游源码里本来就有的语句不是私有内容，不计。
    命中内容只返回给调用方（维护者终端），绝不写入发布文件。"""
    tasks = sources()
    by_case = {t['case_id']: t for t in tasks.values()}
    originals = {t['source']: ''.join((common.ROOT / t['source']).read_text(encoding='utf-8').split())
                 for t in tasks.values()}
    owners = {t['source']: t['id'] for t in tasks.values()}
    directory = Path(directory)
    scanned = sorted(p for p in directory.iterdir()
                     if p.is_file() and p.name not in SEALED + ('isolation.json',))
    texts = [p.read_bytes() for p in scanned]
    public = ''.join(''.join(t.decode('utf-8').split()) for t in texts)
    private, values, hits = {}, {}, []

    def learn(text, source):
        for part in text.replace('{', ';').replace('}', ';').split(';'):
            norm = ''.join(part.split())
            if len(norm) >= 24 and norm not in originals[source]:
                private.setdefault(norm, owners[source])

    vault = Path(vault)
    legacy_files = 0
    for folder in sorted((vault / 'formal-409/cases').glob('M-*')):
        if folder.name not in tasks:
            continue
        source = tasks[folder.name]['source']
        path = folder / 'contract.json'
        try:
            contract = common.parse(path.read_bytes()) if path.is_file() else {}
        except ValueError:
            contract = {}               # 作者正在写入的半截文件：没有可学习的登记值，按空处理；该题此时也不会被发布为已建立
        for path in sorted(folder.rglob('*.rs')):
            learn(path.read_text(encoding='utf-8'), source)
        for o in (contract.get('keep') or {}).get('observations') or []:
            for key in ('expected', 'wrong'):
                v = o.get(key)
                if isinstance(v, str) and len(v.strip()) >= 4 and ''.join(v.split()) not in originals[source]:
                    values.setdefault(''.join(v.split()), folder.name)
    if legacy is not None:
        legacy = Path(legacy)
        for path in sorted(legacy.glob('cases/*/*.rs')):
            if path.parent.name not in by_case:
                continue
            learn(path.read_text(encoding='utf-8'), by_case[path.parent.name]['source'])
            legacy_files += 1
    for fragment, task in sorted(private.items()):
        if fragment in public:
            hits.append(dict(kind='statement', task=task, where=fragment[:60]))
    for value, task in sorted(values.items()):
        if ('"%s"' % value) in public or (len(value) >= 8 and value in public):
            hits.append(dict(kind='value', task=task, where=value[:40]))
    return dict(public_files=len(texts), public_characters=len(public), private_statements=len(private),
                private_values=len(values), legacy_files=legacy_files, hits=hits, passed=not hits)
