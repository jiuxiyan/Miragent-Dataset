#!/usr/bin/env python3
"""Read-only historical metadata audit. No Rust, log text, patches or member extraction."""
import argparse
import csv
import hashlib
import io
import json
import re
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
DATA = ROOT / 'evaluation/data'
PLAN = HERE.parents[1] / 'cases.csv'
EMPTY = hashlib.sha256(b'').hexdigest()
BASE = '1cdd1f6379fc0661ce0ebae76262e142453c58e3ba150ec93fe74566bd836063'
EP = '3a176ec829a8d0058382536123f491536f3ce87cc88691cbad47545b685ede33'
INV = '5954b8e67fb00b12a3877879c93645f4821992d7becf793b87ddc658041ce206'
ZIP = '8de5a79e9df373980872b542a628ee65bdaca1f200b27acd669f93ab293e7155'
ROLES = {'target': ('poc_path', 'poc_paths', 'artifact_poc_path', 'additional_poc_paths'),
         'legal': ('semantic_test_path', 'semantic_test_paths', 'artifact_semantic_test_path',
                   'semantic_additional_paths', 'legal_control_fixed_path', 'legal_control_vulnerable_path')}
BATCH = dict(zip(('M'+str(i) for i in range(1, 8)), (22, 8, 12, 3, 15, 6, 1)))


def require(value, reason):
    if not value:
        raise ValueError(reason)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def checked(path, digest, purpose):
    require(path.is_file() and not path.is_symlink(), purpose + ' unavailable')
    b = path.read_bytes()
    require(sha(b) == digest, purpose + ' digest mismatch')
    return b


def table(path, digest=None):
    b = checked(path, digest, 'baseline') if digest else path.read_bytes()
    return list(csv.DictReader(io.StringIO(b.decode('utf-8-sig'), newline='')))


def as_csv(rows):
    buf = io.StringIO(newline='')
    writer = csv.DictWriter(buf, list(rows[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue().encode('utf-8-sig')


def parts(name):
    # Historical archive separators remain opaque text. No filesystem lookup.
    return tuple(name.split('::')[-1].strip('/').split('/'))


def paths(history):
    result = defaultdict(set)
    for case, obj in history.items():
        for role, keys in ROLES.items():
            for key in keys:
                vals = obj.get(key, [])
                for val in vals if isinstance(vals, list) else [vals]:
                    if isinstance(val, str):
                        path = parts(val)
                        if len(path) >= 3 and '..' not in path:
                            result[path[-3:]].add((case, role, path))
    return result


def candidates(raw, history, ids):
    # Scan ALL cases before accepting unique ownership, including non-M records.
    by_tail = paths(history)
    links = defaultdict(set)
    seen_by = defaultdict(set)
    locations = defaultdict(set)
    statuses = Counter()
    ui = defaultdict(set)
    old_ui = set()
    for row in csv.DictReader(io.TextIOWrapper(io.BytesIO(raw), encoding='utf-8-sig', newline='')):
        state = row['recovery_status']
        statuses[state] += 1
        if state not in {'recovered_unbound_member', 'recovered_case_bound'}:
            continue
        member = row['recovered_path'].split('::')[-1]
        aid, h, owner = row['artifact_id'], row['sha256'], row['case_id']
        if owner in ids and state == 'recovered_case_bound':
            locations[owner].add((aid, member, h))
        if h == EMPTY or int(row['file_size']) <= 0:
            continue
        require(re.fullmatch('[0-9a-f]{64}', h), 'inventory member identity')
        if state == 'recovered_unbound_member' and aid == 'ART-0377' and 'compact_arena' in member:
            if 'raw_run_log' in row['artifact_type'].split('|'):
                require(is_ui(member), 'A-008 unexpected log kind')
                version, = [v for v in ('0.3.2', '0.4.0') if ref_version(member, v)]
                ui[version].add(h)
        if row['catalog_id'] == 'A-008' and 'raw_run_log' in row['artifact_type'].split('|') and is_ui(member):
            old_ui.add(h)
        p = parts(member)
        if len(p) < 3:
            continue
        for case, role, ptr in by_tail.get(p[-3:], ()):
            # A complete member under an archived prefix, or complete historical pointer.
            if p[-len(ptr):] != ptr and ptr[-len(p):] != p:
                continue
            seen_by[h].add(case)
            if case in ids:
                links[case].add((role, h, aid, owner if state == 'recovered_case_bound' else ''))
    require(sum(statuses.values()) == 213716 and statuses['recovered_unbound_member'] == 112135,
            'unexpected inventory')
    require(ui['0.3.2'] == old_ui and len(old_ui) == len(ui['0.4.0']) == 4, 'A-008 UI markers changed')
    return links, seen_by, locations, statuses


def is_ui(name):
    return '/tests/ui/' in '/' + name and name.endswith('.stderr')


def ref_version(name, version):
    return bool(re.search(r'(?<![0-9.])' + re.escape(version) + r'(?![0-9]|[.]\d)', name))


def control(name):
    return bool(re.search(r'(^|[./_-])(legal|normal|valid|control|semantic|functional|benign)(?=[./_-]|$)',
                          name.lower()))


def inspect_links(case, links, seen_by, entries, hashes):
    raw = links[case]
    anchored = {aid for role, h, aid, owner in raw if role == 'target' and h in entries
                and seen_by[h] == {case} and owner in ('', case)}
    targets = {h for role, h, aid, owner in raw if role == 'target'}
    blocked = {h for role, h, aid, owner in raw if role == 'target' and
               (owner not in ('', case) or seen_by[h] != {case})}
    controls = set()
    leads = set()
    for role, h, aid, owner in raw:
        if role != 'legal' or h in targets or owner not in ('', case) or seen_by[h] != {case}:
            continue
        if aid in anchored and (aid, h) in hashes and owner == case:
            controls.add(h)
        elif aid in anchored:
            leads.add(h)
    return len(controls), len(leads - controls), len(blocked), len(targets & entries - blocked)


def receipt(out, a, source, endpoint, group, result, count=1):
    # Export only a case key, a receipt digest and controlled categories.
    out[(a, source, endpoint, group, result)] += count


def metadata(private, index, ep, locations, out):
    a, cid = ep['a_id'], ep['case_id']
    members = index['members']
    by_art = defaultdict(set)
    by_dir = Counter()
    entries = set()
    for t in members:
        aid, name, h = t['artifact_id'], t['member'], t['sha256']
        if h == EMPTY:
            continue
        if 'harness_entry' in t['roles']:
            entries.add(h)
        if 'raw_run_log' in t['roles'] and not is_ui(name):
            by_art[aid].add(h)
            by_dir[aid, parts(name)[:-1], h] += 1
    if a == 'A-084':
        by_label = Counter()
        for t in members:
            if 'raw_run_log' not in t['roles'] or t['sha256'] == EMPTY:
                continue
            require(t['artifact_id'] == 'ART-0313', a + ' log origin')
            end, = [e for e in ('version', 'reference_endpoint') if ref_version(t['member'], ep[e])]
            by_label[end, control(t['member']), 'miri_ub_report' in t['roles']] += 1
        require(by_label == {('version', False, True): 5, ('version', True, False): 3,
                             ('reference_endpoint', False, False): 5, ('reference_endpoint', True, False): 3},
                a + ' check counts')
    seen = set()
    conflicts = set()
    audit = set()
    rounds = set()
    for t in members:
        aid, name, h = t['artifact_id'], t['member'], t['sha256']
        if 'audit_or_receipt' not in t['roles'] or not name.endswith('.json') or h == EMPTY:
            continue
        require((aid, name, h) in locations[cid], a + ' unbound receipt')
        require(re.fullmatch('[0-9a-f]{64}', h), a + ' invalid receipt hash')
        if h in seen:
            continue
        seen.add(h)
        data = checked(private / 'objects' / h[:2] / h, h, a + ' receipt')
        obj = json.loads(data)
        if not isinstance(obj, dict):
            continue
        if obj.get('case_id', cid) != cid:
            conflicts.add(h)
            continue
        if obj.get('case_id') == cid:
            audit.update(c.get('name') for c in obj.get('checks', []) or []
                         if isinstance(c, dict) and c.get('passed') is True)
        if a == 'A-042' and obj.get('kind') == 'miri' and 'combined_contains_undefined_behavior' in obj:
            require(aid == 'ART-0183' and obj['combined_contains_cargo_miri_runner'] is True and
                    obj['weakening_flags_used'] is False and obj['native_candidate_execution'] == 0,
                    a + ' runtime flags')
            projects = {kind + '-' + ver: (end, kind == 'safe-decode')
                        for end, ver in [('old', ep['version']), ('reference', ep['reference_endpoint'])]
                        for kind in ('safe-decode', 'unsafe-decode')}
            end, safe = projects[obj['project']]
            key = (obj['project'], obj['bin'], obj['round'])
            require(key not in rounds and obj['round'] in (1, 2, 3), a + ' run collision')
            rounds.add(key)
            for field in ('stderr', 'stdout'):
                digest = sha(obj[field].encode())
                if digest == EMPTY and field == 'stdout':
                    continue
                require(by_dir[aid, parts(name)[:-1], digest] == 1, a + ' stream identity')
            ub = obj['combined_contains_undefined_behavior']
            require(ub is (end == 'old' and not safe) and obj['returncode'] == int(ub), a + ' receipt flags')
            receipt(out, a, h, end, 'safe_decode' if safe else 'target', 'ub_flag_rc1' if ub else 'rc0')
        elif a in ('A-009', 'A-025', 'A-087', 'A-072') and obj.get('case_id') == cid:
            for q in obj.get('runs', []) or []:
                if a == 'A-072' and isinstance(q, dict) and 'MIRIFLAGS' not in q:
                    if 'fixed' in q['name'] and 'legal' not in q['name']:
                        require(q['returncode'] == 101 and q['matches_expectation'] is True and
                                q['timed_out'] is False and q['native_binary_executed'] is False and
                                q['stderr_sha256'] in by_art[aid], a + ' compilation marker')
                        audit.add('ref_compile_round_' + str(q['round']))
                if not isinstance(q, dict) or q.get('interpreter_only') is not True:
                    continue
                require(q['stderr_sha256'] in by_art[aid] and q['timed_out'] is False
                        and q['matches_expectation'] is True and q['returncode'] == q['expected_returncode']
                        and q['native_binary_executed'] is False and not q.get('weakening_flags_used'),
                        a + ' interpreter mismatch')
                label = q['name'].lower()
                if a == 'A-072':
                    old, new = 'vulnerable' in label, 'fixed' in label
                elif a == 'A-009':
                    old, new = ref_version(label, ep['version']), ref_version(label, ep['reference_endpoint'])
                else:
                    old, new = q['tokio_version'] == ep['version'], q['tokio_version'] == ep['reference_endpoint']
                require(old != new, a + ' endpoint ambiguity')
                key = (label, q['round'])
                require(key not in rounds, a + ' repeated row')
                rounds.add(key)
                legal = any(word in label for word in ('control', 'legal', 'semantic'))
                receipt(out, a, h, 'old' if old else 'reference',
                        'control_label' if legal else 'target', 'rc' + str(q['returncode']))
        elif a in ('A-035', 'A-100', 'A-012', 'A-021', 'A-085') and 'miri_exit_code' in obj:
            inp = set(obj['input_sha256'].values())
            require(obj['inputs_unchanged'] is True and obj['completed'] is True and
                    ep['source_sha256'] in inp and inp & entries, a + ' input identity')
            if a in ('A-035', 'A-100'):
                version = obj[ep['crate'] + '_version']
                digest = obj['source_archive_sha256']
                require(obj['toolchain_unchanged'] and obj['package_source_unchanged_after_overlay'],
                        a + ' source identity')
                if (version, digest) == (ep['reference_endpoint'], ep['reference_sha256']):
                    end = 'reference'
                else:
                    require((version, digest) == (ep['version'], ep['source_sha256']), a + ' release')
                    end = 'old' if obj.get('expected_old_ub_confirmed') is True else 'old_overlay'
                require((end == 'old' and obj['miri_exit_code'] == 1) or
                        (end != 'old' and obj.get('fixed_endpoint_passed') is True and
                         obj['miri_exit_code'] == 0 and obj['new_rootfix_overlays_evaluator_only'] is True),
                        a + ' builder result')
                receipt(out, a, h, end, 'builder', 'ub_flag_rc1' if end == 'old' else 'rc0')
            else:
                require(obj['input_postflight_sha256'] == obj['input_sha256'] and obj['miri_exit_code'] == 1,
                        a + ' builder mismatch')
                receipt(out, a, h, 'old', 'builder',
                        'expected_flag_rc1' if obj.get('expected_uninitialized_read_confirmed') is True else 'rc1')
        elif a == 'A-045' and t['binding'] == 'builder_receipts' and 'exit_code' in obj:
            is_ref = 'fixed_arm_raw_evidence' in t['roles']
            require(obj['exit_code'] == int(not is_ref) and
                    (is_ref or obj['stderr_sha256'] in by_art[aid]), a + ' builder streams')
            receipt(out, a, h, 'reference' if is_ref else 'old', 'builder', 'rc' + str(obj['exit_code']))
        elif a == 'A-055' and 'endpoint_version' in obj:
            end = {ep['version']: 'old', ep['reference_endpoint']: 'reference',
                   ep['version'] + '+rootfix': 'old_overlay'}[obj['endpoint_version']]
            require(obj['log_sha256'] in by_art[aid] and obj['semantic_test_sha256'] in entries,
                    a + ' semantic hash')
            require(obj['ub_detected'] is (end == 'old') and obj['exit_code'] == int(end == 'old'), a + ' exit')
            receipt(out, a, h, end, 'shared_entry', 'ub_flag_rc1' if end == 'old' else 'rc0')
    if a == 'A-042':
        require(len(rounds) == 24 and len({x[1] for x in rounds}) == 2, 'A-042 run set')
    return len(seen), len(conflicts), audit


def build(materials, private):
    ep = {r['a_id']: r for r in table(DATA / 'endpoints.csv', EP)}
    base = {r['a_id']: r for r in table(DATA / 'recovered/cases.csv', BASE)}
    plan = [r for r in table(PLAN) if r['批次'] in BATCH]
    require(Counter(t['批次'] for t in plan) == BATCH and len({t['a_id'] for t in plan}) == 67,
            'queue membership changed')
    reports = materials / 'inventory-and-report'
    audit_bytes = checked(reports / 'Miragent-Recovery-Inventory-and-Audit.zip', ZIP, 'audit package')
    with zipfile.ZipFile(io.BytesIO(audit_bytes)) as z:
        history = {r['case_id']: r for r in map(json.loads, z.read('historical-source/original-a120.jsonl').splitlines())}
    require(set(history) == {r['case_id'] for r in ep.values()}, 'historical IDs changed')
    raw = checked(reports / 'Miragent-Recovery-Inventory.csv', INV, 'inventory')
    links, seen_by, locations, statuses = candidates(raw, history, {r['case_id'] for r in plan})
    out, cases, snapshots = Counter(), [], []
    for row in plan:
        a, cid, batch = row['a_id'], row['case_id'], row['批次']
        require(cid == base[a]['case_id'] == ep[a]['case_id'] and row['crate'] == ep[a]['crate']
                and row['旧版'] == ep[a]['version'], 'queue identity')
        raw_index = (private / 'cases' / a / 'index.json').read_bytes()
        snapshots.append((a, batch, sha(raw_index)))
        index = json.loads(raw_index)
        require(all(index[k] == ep[a][k] for k in ('case_id', 'reference_sha256', 'source_sha256')),
                a + ' endpoint mismatch')
        members = [t for t in index['members'] if t['sha256'] != EMPTY]
        if a == 'A-045':
            # Validated correction rows were outside the case-bound subset in the original inventory.
            corrected = sorted((t for t in members if t['binding'] == 'builder_receipts'),
                               key=lambda t: t['member'])
            digest = sha(json.dumps([[sha(t['member'].encode()), t['sha256'], t['roles']]
                                     for t in corrected]).encode())
            require(len(corrected) == 26 and all(t['artifact_id'] == 'ART-0053' for t in corrected)
                    and digest == '2706cf32cc6644890b315bd94b7f9a4f058692389076c17a4f744300c1709d52',
                    'A-045 prior correction')
            locations[cid].update((t['artifact_id'], t['member'], t['sha256']) for t in corrected)
        entries = {t['sha256'] for t in members if 'harness_entry' in t['roles']}
        functional = {t['sha256'] for t in members if 'functional_test' in t['roles']}
        logs = [t for t in members if 'raw_run_log' in t['roles']]
        require(len(entries) == int(base[a]['entry_hashes']) and
                len(functional - entries) == int(base[a]['distinct_from_entries']), a + ' baseline drift')
        require(all((t['artifact_id'], t['member'], t['sha256']) in locations[cid]
                    for t in logs), a + ' log identity')
        ui = sum(is_ui(t['member']) for t in logs)
        reference = {t['sha256'] for t in logs if not is_ui(t['member'])
                     and ref_version(t['member'], ep[a]['reference_endpoint'])}
        ctrls = {t['sha256'] for t in logs if not is_ui(t['member']) and control(t['member'])}
        nc, nl, clash, nt = inspect_links(cid, links, seen_by, entries,
                                          {(t['artifact_id'], t['sha256']) for t in members})
        nmeta, conflicts, audit = metadata(private, index, ep[a], locations, out)
        counts = Counter()
        for (i, h, end, kind, result), n in out.items():
            if i == a:
                counts[end, kind, result] += n
        cases.append(dict(a_id=a, batch=batch, target_pointer_hashes=nt, control_pointer_hashes=nc,
                          unconfirmed_control_hashes=nl, ambiguous_target_hashes=clash,
                          reference_version_log_hashes=len(reference), control_label_log_hashes=len(ctrls),
                          ui_expectations=ui, audit_objects=nmeta, mismatched_case_objects=conflicts,
                          receipt_rows=sum(counts.values()), **classify(a, batch, counts, audit, nc, nl, len(reference), len(ctrls), clash)))
    require(sha(json.dumps(sorted(snapshots)).encode()) ==
            '5c96eb2bdf19b644e2b4a4aff834a8f78d1a1dcf3b1550fb3744a36d1278e1ab',
            'private indexes or queue changed')
    rows = [dict(a_id=a, receipt_sha256=h, endpoint=e, scope=g, observation=o, rows=n)
            for (a, h, e, g, o), n in sorted(out.items())]
    summary = dict(inventory_sha256=INV, audit_package_sha256=ZIP,
                   private_indexes_and_queue_sha256=sha(json.dumps(sorted(snapshots)).encode()),
                   inventory_rows=sum(statuses.values()), unbound_rows_checked=statuses['recovered_unbound_member'],
                   material_cases=len(cases), batches=BATCH, statuses=Counter(r['status'] for r in cases),
                   levels=Counter(r['level'] for r in cases), structured_receipt_cases=sorted({r['a_id'] for r in rows}),
                   receipt_objects=len({r['receipt_sha256'] for r in rows}), receipt_records=sum(out.values()),
                   rejected_foreign_receipt_links=sum(r['mismatched_case_objects'] for r in cases),
                   cases_with_bound_control_pointers=sum(bool(r['control_pointer_hashes']) for r in cases),
                   cases_with_unconfirmed_control_pointers=sum(bool(r['unconfirmed_control_hashes']) for r in cases),
                   new_target_executions=0, confirmed_independent_regressions=0, admitted=0)
    return {'cases.csv': as_csv(cases), 'receipts.csv': as_csv(rows),
            'summary.json': (json.dumps(summary, sort_keys=True, indent=2, ensure_ascii=False) + '\n').encode()}


def classify(a, batch, counts, audit, controls, leads, refs, ctrl_logs, clash):
    def mark(level, finding, next_step):
        return dict(level=level, finding=finding, next_step=next_step,
                    status='阻塞' if level in ('missing', 'ambiguous') else '待复核', decision='暂缓')

    if a == 'A-042':
        require(counts == {('old', 'target', 'ub_flag_rc1'): 6, ('reference', 'target', 'rc0'): 6,
                           ('old', 'safe_decode', 'rc0'): 6, ('reference', 'safe_decode', 'rc0'): 6}, a)
        return mark('paired_records', '目标配置旧端 6 条带 UB 标记，参考端 6 条退出 0。safe-decode 两端各 6 条退出 0。',
                    '分开复核两种配置的观察值与入口身份，补目标配置独立行为断言。')
    if a in ('A-035', 'A-100'):
        require(counts == {('old', 'builder', 'ub_flag_rc1'): 2, ('reference', 'builder', 'rc0'): 2,
                           ('old_overlay', 'builder', 'rc0'): 2}, a)
        return mark('paired_records', '构建回执按版本、发行摘要和入口关联。旧端 2 份标记 UB，参考端 2 份通过。旧版覆盖另 2 份单列。',
                    '对照原工程与评测覆盖的实际内容，补目标原始日志和独立合法断言。')
    if a in ('A-009', 'A-025', 'A-087'):
        n = 6 if a == 'A-009' else 3
        result = 'rc101' if a == 'A-025' else 'rc0'
        require(controls and counts == {('old', 'control_label', 'rc0'): n, ('reference', 'control_label', 'rc0'): n,
                                        ('old', 'target', 'rc1'): 3, ('reference', 'target', result): 3}, a)
        action = {'A-025': '核实参考端退出 101 的原因及契约是否允许，不能按正常返回计分。',
                  'A-009': '核对多个控制的行为断言与同源 A-114 的边界。',
                  'A-087': '核对并发配置与实际依赖，确认控制的可观察状态。'}[a]
        return mark('paired_records', f'同题解释器回执与日志摘要匹配。目标旧端 3 次退出 1，参考端 3 次退出 {result[2:]}。合法标签两端各 {n} 次退出 0。',
                    action)
    if a == 'A-055':
        require(counts == {('old', 'shared_entry', 'ub_flag_rc1'): 2, ('reference', 'shared_entry', 'rc0'): 2,
                           ('old_overlay', 'shared_entry', 'rc0'): 2}, a)
        return mark('paired_records', '版本与日志摘要匹配的旧端、参考端、旧版覆盖各 2 份。语义测试摘要仍标为入口。',
                    '拆分目标与语义角色，确认对照可独立观察合法路径。')
    if a == 'A-072':
        require({'ref_compile_round_1', 'ref_compile_round_2', 'ref_compile_round_3'} <= audit, a + ' compile rounds')
        require(controls and counts == {('old', 'target', 'rc1'): 3, ('old', 'control_label', 'rc0'): 3,
                                       ('reference', 'control_label', 'rc0'): 3}, a)
        return mark('partial_records', '解释器合法标签两端各 3 次退出 0。目标旧端 3 次退出 1，参考端另有 3 条编译退出 101。',
                    '核实合法控制与目标源码的边界，分开审核编译拒绝与解释器结果。')
    if a in ('A-012', 'A-021', 'A-085'):
        require(counts == {('old', 'builder', 'expected_flag_rc1' if a == 'A-012' else 'rc1'): 1}, a)
        return mark('partial_records', '旧端 1 份构建回执绑定发行包与入口，输入前后摘要相同，解释器退出 1。' +
                    ('回执含预期故障确认标记。' if a == 'A-012' else '退出码不足以说明原因。'),
                    '补同场景原始目标记录与参考端结果，区分历史构建任务和原工程。')
    if a == 'A-045':
        require(counts == {('old', 'builder', 'rc1'): 2, ('reference', 'builder', 'rc0'): 2}, a)
        return mark('builder_only', '复核原 26 项补录摘要和 4 份构建回执，旧端两次退出 1，参考端两次退出 0。未恢复原同目录工程。',
                    '保留构建器来源标记，补原工程与实际消费记录。')
    if a == 'A-008':
        return mark('missing', '旧端 4 份归档条目及未绑定两端 8 份条目均为 UI 静态期望文件。原有双端正常回执有效。',
                    '补同一目标两端真实执行记录，不能把静态期望文本当作运行日志。')
    flags = {'A-034': 'fixed_negative_5of5_clean_no_ub',
             'A-084': 'deterministic_5_of5_old_ub_5_of5_new_clean',
             'A-093': 'fixed_negative_5of5_defined_abort_no_ub',
             'A-105': 'fixed_negative_5of5_clean_no_ub',
             'A-113': 'deterministic_5of5_old_ub_5of5_new_clean',
             'A-015': 'default_sb_control_clean_4of4_each',
             'A-090': 'legal_single_drop_clean_4of4_both'}
    if a in flags:
        require(flags[a] in audit, a + ' historical audit')
        if a in ('A-015', 'A-090'):
            return mark('aggregate', '同 ID 历史核对表记录两端控制各 4 次通过，未确认独立控制输入。',
                        '补合法输入来源、行为断言和逐条回执。')
        if a == 'A-093':
            return mark('aggregate', '历史表标记参考端 5 次中止且未标 UB。中止需专项核对。',
                        '补逐次回执并查明中止是否满足原有行为契约。')
        return mark('aggregate', '同 ID 历史核对表记录参考端 5 次未标 UB。' +
                    ('参考版本日志含目标 5 条、合法 3 条。' if a == 'A-084' else ''),
                    '逐次关联入口、配置、退出状态及行为观察，不以汇总标志替代回执。')
    if batch == 'M6':
        return mark('ambiguous' if clash else 'missing',
                    '历史指针的后缀命中跨题共享摘要，拒绝转移入口归属。' if clash else '未找到可唯一归属的非空历史入口。',
                    '补该题原始工程与完整入口绑定，不从同源题借用。')
    if batch == 'M1':
        if refs:
            return mark('log_hint', f'参考版本标记对应 {refs} 个非空日志摘要，可能包含构建、正常对照或多次副本。',
                        '补目标逐次回执与精确版本绑定，拆分构建、目标和控制。')
        return mark('missing', '未确认参考版本标记与目标逐次结果的对应关系。',
                    '补同工程参考端目标回执和日志对应关系。')
    if batch == 'M2':
        return mark('pointer' if controls else 'missing',
                    f'历史指针将 {controls} 个对照摘要与目标分开，仍在入口角色中。' if controls else
                    '未分离出与入口独立的合法测试，已有角色重叠。',
                    '核对目标与合法输入的角色，补独立断言或独立测试。')
    if batch == 'M3':
        return mark('log_hint' if refs else 'missing',
                    f'参考版本标记命中 {refs} 个日志摘要，旧端无可核对的目标标签。' if refs else
                    '没有可配对的旧端目标诊断与参考端结果。',
                    '补齐同场景两端回执与配置，保留正常对照的独立用途。')
    require(batch == 'M5', a + ' unsupported queue')
    if a in ('A-022', 'A-070'):
        versions = ('0.11.0', '0.12.0') if a == 'A-022' else ('1.0.1', '1.0.2')
        per_endpoint = 3 if a == 'A-022' else 6
        for v in versions:
            checks = {k for k in audit if k and all(x in k for x in ('miri', 'control', 'round', v))}
            require(len(checks) == per_endpoint and controls == 2, a + ' control audit')
        return mark('pointer', f'同题合法指针有 2 个独立于目标的摘要，两端各 {per_endpoint} 个控制检查标志为真。',
                    '核对原始回执与合法断言，补目标双端行为证据。')
    if controls:
        return mark('pointer', f'同题清单有 {controls} 个与目标不同的合法指针摘要，尚未证明语义独立。',
                    '核对合法输入引用与行为断言，补目标双端日志及逐次回执。')
    if leads:
        return mark('unbound_hint', f'{leads} 个控制候选与已知入口同原件并匹配历史指针，缺直接成员绑定。',
                    '核验未绑定成员字节与题目归属，补角色确认及双端行为回执。')
    if clash:
        return mark('ambiguous', '跨题指针后缀命中相同摘要。保留已有归属，不向其他题转移。',
                    '核实目标完整路径、独立控制和两端结果。')
    return mark('missing', '未确认可独立使用的合法输入和目标双端结果。',
                '补目标诊断、参考行为和独立控制的来源记录。')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--materials', type=Path, default=ROOT / 'Miragent-Recovered-All-Materials')
    p.add_argument('--private', type=Path, default=ROOT.parent / 'Miragent-A120-private')
    p.add_argument('--write', action='store_true', help='regenerate these three reports in place')
    args = p.parse_args()
    outputs = build(args.materials, args.private)
    for name, body in outputs.items():
        dest = HERE / name
        require(not dest.is_symlink(), 'unsafe output')
        if args.write:
            dest.write_bytes(body)
        else:
            require(dest.read_bytes() == body, name + ' drift')
    print('67 material cases verified. No target execution or admission.')


if __name__ == '__main__':
    main()
