"""Miri 407. Offline validation only. The evaluator supplies the trusted pin separately."""
from collections import Counter, OrderedDict
import re

from common import (SCHEMA_HISTORY, SCHEMA_REQUEST, SCHEMA_STORE, check, digest, mark, parse, read,
                    sha, index)

PASS = 'pass'
REJECTED = ('behavior_changed', 'undefined_behavior', 'entry_violation', 'target_rejected',
            'build_rejected', 'semantic_rejected')
UNRESOLVED = ('evaluator_timeout', 'infra_error', 'invalid_measurement', 'not_run', 'not_admitted')
PENDING = UNRESOLVED[:3]
SUBMISSION_STATES = ('delivered', 'no_patch', 'method_timeout')
RECEIPT_FIELDS = frozenset((
    'code', 'timed_out', 'memory_waited', 'outcome', 'summary', 'tests', 'order', 'events',
    'rejects', 'attributed', 'diagnostic', 'candidate_sha256', 'composed_sha256', 'contract_version',
    'sandbox', 'duration_ns', 'stdout_sha256', 'stderr_sha256', 'tree_sha256', 'argv_sha256',
    'spec', 'client', 'ordinal', 'trial', 'instance', 'execution', 'raw_sha256'))
KINDS = ('target', 'inherited', 'keep', 'entry', 'behavior')
DIGEST_FIELDS = ('composed_sha256', 'stdout_sha256', 'stderr_sha256', 'tree_sha256',
                 'argv_sha256', 'raw_sha256', 'instance', 'spec', 'execution')


def fields(obj, keys, message):
    check(type(obj) is dict and obj.keys() == set(keys), message)


def unseal(obj, name):
    return mark({k: v for k, v in obj.items() if k != name})


def reduce_checks(states):
    states = tuple(states)
    if not states:
        return 'not_run'
    for reason in UNRESOLVED:
        if reason in states:
            return reason
    return next((s for s in states if s != PASS), PASS)


def request_key(suite_id, run, method, row):
    return mark([suite_id, run, method, row['id'], row['state'], row['source_sha256'], row['selection_sha256']])


def build_key(trial, plan, composed, argv, tree):
    """Commitment from independent pre-execution assembly, before collecting any receipts."""
    return mark([trial, mark(plan), composed, argv, tree])


def execution_key(nonce, trial, spec, ordinal):
    return mark([nonce, trial, spec, ordinal])


def validate_plan(task, held):
    check(held['binding'] == unseal(held, 'binding'), 'semantic record digest')
    plans = held['plans']
    check(type(plans) is list and plans, 'execution schedule')
    keys = set()
    for p in plans:
        kind, name = p['kind'], p['slot']
        check(kind in KINDS and type(name) is str and name and (kind, name) not in keys, 'profile identity')
        keys.add((kind, name))
        check(type(p['repeat']) is int and p['repeat'] == (3 if kind in ('keep', 'behavior') else 1),
              'required repetitions')
        check(p['sandbox'] is True and digest(p['client']) and digest(p['argv']), 'execution requirements')
        check(type(p['flags']) is list and all(type(x) is str for x in p['flags']), 'ordered flags')
        check(p['target'] in ('aarch64-apple-darwin', 'i686-unknown-linux-gnu'), 'execution platform')
        tests, points = p['tests'], p['points']
        check(type(tests) is list and len(tests) == len(set(tests)) and all(digest(t) for t in tests), 'test identity')
        check(type(points) is list and len({o[0] for o in points}) == len(points) and
              all(len(o) == 2 and digest(o[0]) and o[1] in tests for o in points), 'observation identity')
        if kind == 'target':
            check(p['runner'] == 'ui' and not tests and not points, 'official schedule')
        else:
            check(p['runner'] in ('libtest', 'in-crate', 'instrumented') and tests, 'semantic schedule')
            check(bool(points) == (kind != 'inherited'), 'missing observation schedule')
    req = [dict(kind='target', slot=p['slot'], binding=mark(p)) for p in plans if p['kind'] == 'target']
    check(req and any(k == 'inherited' for k, _ in keys) and any(k == 'keep' for k, _ in keys), 'missing schedule')
    req.append(dict(kind='semantic', slot='heldout', binding=held['binding']))
    check(req == task['requirements'] and task['contract'] == held['contract'] and task['id'] == held['id'],
          'requirements differ from suite')


def check_receipt(r, sub, task, plan, ordinal, prepared, nonce, seen):
    fields(r, RECEIPT_FIELDS, 'receipt fields')
    check(all(digest(r[k]) for k in DIGEST_FIELDS), 'receipt digests')
    check(r['candidate_sha256'] == sub['source_sha256'] and r['trial'] == sub['trial'], 'receipt of another candidate')
    check(r['contract_version'] == task['contract'], 'receipt of another contract')
    check(r['spec'] == mark(plan) and r['client'] == plan['client'], 'wrong configuration or client')
    check(type(r['ordinal']) is int and r['ordinal'] == ordinal, 'repeat identity')
    check(r['execution'] == execution_key(nonce, sub['trial'], r['spec'], ordinal), 'execution identity')
    check(r['instance'] not in seen and r['raw_sha256'] not in seen, 'reused execution')
    seen.update((r['instance'], r['raw_sha256']))
    entry = task['editable'][0]
    check(r['tree_sha256'] == mark({entry: r['composed_sha256'], **task['support']}), 'compiled tree')
    check(prepared == build_key(sub['trial'], plan, r['composed_sha256'], r['argv_sha256'], r['tree_sha256']),
          'compiled source or arguments differ from the prepared build')
    if plan['kind'] == 'target':
        check(r['composed_sha256'] == sub['source_sha256'] and r['argv_sha256'] == plan['argv'], 'official build')
    if plan['runner'] == 'instrumented':
        check(r['argv_sha256'] == plan['argv'], 'observation arguments')
        if plan['kind'] == 'entry':
            check(r['composed_sha256'] == sub['source_sha256'], 'instrumented entry changed candidate bytes')
    check(type(r['code']) is int or r['code'] is None, 'exit code')
    check(type(r['outcome']) is str and re.fullmatch(r'ok|compile_error|test_fail|timeout|miri:\w+|exit:(-?\d+|None)', r['outcome']),
          'outcome')
    check(all(type(r[k]) is bool for k in ('timed_out', 'memory_waited', 'sandbox', 'diagnostic')), 'flags')
    check(type(r['duration_ns']) is int and r['duration_ns'] >= 0, 'duration')
    check(r['summary'] is None or (type(r['summary']) is list and len(r['summary']) == 5
                                    and all(type(n) is int and n >= 0 for n in r['summary'])), 'test summary')
    tests = set(plan['tests'])
    check(type(r['tests']) is dict and all(v in ('ok', 'FAILED', 'ignored') for v in r['tests'].values()), 'test states')
    check(r['tests'].keys() <= tests, 'unknown test')
    for key in ('order', 'attributed', 'rejects'):
        values = r[key]
        check(type(values) is list and len(set(values)) == len(values), 'duplicate ' + key)
        valid = {o[0] for o in plan['points']} if key == 'rejects' else tests
        check(set(values) <= valid, 'foreign ' + key)
    check(type(r['events']) is list and all(type(e) is list and len(e) == 2 and type(e[1]) is bool
                                           for e in r['events']), 'events')
    ids = [e[0] for e in r['events']]
    check(len(set(ids)) == len(ids) and set(ids) <= {o[0] for o in plan['points']}, 'foreign or repeated observation')


def bind(measurement, task, submission, held, nonce, seen):
    """Reject identity errors before making a completeness or candidate judgment."""
    state = measurement.get('state')
    if state != 'observed':
        fields(measurement, ('state', 'report'), 'pending measurement fields')
        check(state in PENDING, 'unknown measurement state')
        report = measurement['report']
        check(type(report) is str and report.strip() and len(report) <= 160
              and all(c.isprintable() for c in report), 'unresolved measurement needs a report')
        return
    fields(measurement, ('state', 'engine', 'guard', 'targets', 'semantic', 'prepared'), 'measurement fields')
    check(measurement['engine'] == 'miri', 'engine')
    fields(measurement['guard'], ('ok',), 'guard')
    check(type(measurement['guard']['ok']) is bool, 'entry guard record')
    plans = held['plans']
    fields(measurement['targets'], [p['slot'] for p in plans if p['kind'] == 'target'], 'official configurations')
    fields(measurement['prepared'], [mark(p) for p in plans], 'prepared builds')
    check(all(digest(v) for v in measurement['prepared'].values()), 'prepared digests')
    sem = measurement['semantic']
    check(type(sem) is dict and set(sem) <= set(KINDS[1:]), 'semantic fields')
    for kind, profiles in sem.items():
        check(type(profiles) is dict and profiles.keys() <= {p['slot'] for p in plans if p['kind'] == kind},
              'unknown semantic profile')
    for p in plans:
        runs = get_runs(measurement, p)
        check(type(runs) is list and len(runs) <= p['repeat'], 'unexpected repeats')
        for n, r in enumerate(runs):
            check_receipt(r, submission, task, p, n, measurement['prepared'][mark(p)], nonce, seen)


def get_runs(measurement, plan):
    kind, name = plan['kind'], plan['slot']
    if kind == 'target':
        return [measurement['targets'][name]]
    return measurement['semantic'].get(kind, {}).get(name, [])


def run_state(r, plan):
    """A failure is evidence only after the runner and all required observations are accounted for."""
    if r['memory_waited']:
        return 'infra_error'
    kind, code, outcome = plan['kind'], r['code'], r['outcome']
    if r['timed_out'] or outcome == 'timeout':
        return 'evaluator_timeout'
    invalid = 'invalid_measurement'
    if not r['sandbox'] or code is None or code < 0:
        return invalid
    if outcome == 'compile_error' or outcome.startswith('miri:'):
        if code != 1 or not r['diagnostic']:
            return invalid
        if outcome == 'compile_error':
            return 'build_rejected' if not r['order'] and r['summary'] is None and not r['events'] else invalid
        return 'target_rejected' if kind == 'target' else 'undefined_behavior'
    if r['diagnostic']:
        return invalid
    if kind == 'target':
        if r['summary'] is not None:
            return invalid
        if outcome == 'ok' and code == 0:
            return PASS
        return 'target_rejected' if code > 0 and outcome == 'exit:' + str(code) else invalid
    if r['order'] != plan['tests'] or r['tests'].keys() != set(plan['tests']):
        return invalid
    failed = {key for key, v in r['tests'].items() if v == 'FAILED'}
    if 'ignored' in r['tests'].values() or r['summary'] != [len(r['tests']) - len(failed), len(failed), 0, 0, 0]:
        return invalid
    if (outcome, code) != (('test_fail', 101) if failed else ('ok', 0)):
        return invalid
    if not set(r['attributed']) <= failed:
        return invalid
    # One failure stops the current test only. Later tests must still run.
    expected, stopped = [], set()
    for oid, owner in plan['points']:
        if owner in stopped:
            continue
        hit = oid in r['rejects']
        expected.append([oid, not hit])
        if hit:
            stopped.add(owner)
    if expected != r['events'] or [oid for oid, ok in expected if not ok] != r['rejects']:
        return invalid
    if not failed:
        return PASS if not stopped else invalid
    if set(r['attributed']) != failed:
        return invalid
    if kind == 'inherited':
        return 'behavior_changed'
    if stopped != failed:
        return invalid
    return 'entry_violation' if kind == 'entry' else 'behavior_changed'


def check_states(task, held, measurement):
    checks = OrderedDict()
    if not measurement or measurement['state'] != 'observed':
        reason = measurement['state'] if measurement else 'not_run'
        return OrderedDict((r['slot'], reason) for r in task['requirements'])
    semantic = [PASS if measurement['guard']['ok'] else 'entry_violation']
    for p in held['plans']:
        runs = get_runs(measurement, p)
        values = [run_state(r, p) for r in runs]
        if len(runs) < p['repeat']:
            values.append('invalid_measurement' if runs else 'not_run')
        state = reduce_checks(values)
        if p['kind'] == 'target':
            checks[p['slot']] = state
        else:
            semantic.append(state)
    checks['heldout'] = reduce_checks(semantic)
    return checks


def task_result(task, held, submission, measurement, purpose='formal'):
    if submission is None:
        return dict(status='unresolved', outcome='not_run', submission='missing', checks={})
    if submission['state'] != 'delivered':
        return dict(status='failed', outcome=submission['state'], submission=submission['state'], checks={})
    checks = check_states(task, held, measurement)
    result = reduce_checks(checks.values())
    if purpose == 'formal' and not task.get('admission') and result not in UNRESOLVED:
        result = 'not_admitted'
    return dict(status=PASS if result == PASS else 'unresolved' if result in UNRESOLVED else 'failed',
                outcome=result, submission='delivered', checks=checks)


def aggregate(results, groups):
    fixed = sum(r['status'] == PASS for r in results.values())
    unresolved = sum(r['status'] == 'unresolved' for r in results.values())
    reasons = Counter(r['outcome'] for r in results.values())
    buckets = {}
    for i in sorted(results):
        buckets.setdefault(groups[i], []).append(results[i]['status'])
    macro = None if unresolved else sum(v.count(PASS) / len(v) for v in buckets.values()) / len(buckets)
    return dict(denominator=len(results), fixed=fixed, failed=len(results) - fixed - unresolved, unresolved=unresolved,
                no_patch=reasons['no_patch'], method_timeout=reasons['method_timeout'], outcomes=dict(reasons),
                rate=None if unresolved else fixed / len(results), group_count=len(buckets), group_macro_rate=macro)


class Round:
    """The method is sealed before handoff. Only digests and visible requirements leave intake."""

    def __init__(self, envelope, suite, heldout):
        fields(envelope, ('schema', 'suite', 'run', 'method', 'submissions'), 'history fields')
        check(envelope['schema'] == SCHEMA_HISTORY, 'history schema')
        check(envelope['suite'] == suite['suite'] == unseal(suite, 'suite'), 'expected the current suite')
        check(type(envelope['run']) is str and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,79}', envelope['run']), 'run id')
        fields(envelope['method'], ('version', 'policy'), 'method fields')
        check(all(type(v) is str and v.strip() for v in envelope['method'].values()), 'method version and selection policy')
        check(type(envelope['submissions']) is list, 'submissions')
        self.suite, self.run, self.method = suite, envelope['run'], mark(envelope['method'])
        # The evaluator authenticates the original task contracts. The release authenticates
        # its own roster, scoring code and the specific evaluator used for those contracts.
        self.measurement_suite = suite['measurement_suite']
        check(digest(self.measurement_suite), 'measurement suite')
        self.tasks, self.held = index(suite['tasks']), index(heldout)
        check(self.tasks.keys() == self.held.keys(), 'semantic roster')
        self.groups = {i: t['group'] for i, t in self.tasks.items()}
        check(suite['purpose'] in ('formal', 'calibration'), 'purpose')
        for i, task in self.tasks.items():
            validate_plan(task, self.held[i])
        self.submissions = {}
        selections = {}
        for s in envelope['submissions']:
            fields(s, ('id', 'state', 'source', 'selection'), 'submission fields')
            check(s['id'] in self.tasks and s['id'] not in self.submissions, 'unknown or repeated submission')
            check(s['state'] in SUBMISSION_STATES and type(s['selection']) is dict and s['selection'], 'state or selection')
            entry = dict(s, selection_sha256=mark(s['selection']))
            if s['state'] == 'delivered':
                src = s['source']
                check(type(src) is str and src.strip() and '\r' not in src
                      and not re.search(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', src), 'candidate source')
                entry['source_sha256'] = sha(src.encode())
                entry['unchanged_input'] = entry['source_sha256'] == self.tasks[s['id']]['input']
            else:
                check(s['source'] is None, 'only delivered submissions carry a source')
                entry.update(source_sha256=None, unchanged_input=False)
            entry['trial'] = request_key(self.measurement_suite, self.run, self.method, entry)
            task = self.tasks[s['id']]
            if 'selection_group' in task:
                selected = (entry['state'], entry['source_sha256'], entry['selection_sha256'])
                check(selections.setdefault(task['selection_group'], selected) == selected, 'inconsistent shared input selection')
            self.submissions[s['id']] = entry

    @property
    def request(self):
        requests = []
        for i, v in sorted(self.submissions.items()):
            task = self.tasks[i]
            requests.append(dict(id=i, trial=v['trial'], state=v['state'], source_sha256=v['source_sha256'],
                                 selection_sha256=v['selection_sha256'], input_tree=task['input_tree'],
                                 contract=task['contract'], binding=mark(task['requirements']),
                                 editable=task['editable'], entry=self.held[i]['entry'] if v['state'] == 'delivered' else None))
        return dict(schema=SCHEMA_REQUEST, suite=self.measurement_suite, run=self.run, method=self.method,
                    purpose=self.suite['purpose'], requests=requests)

    def audit(self):
        counts = Counter(v['state'] for v in self.submissions.values())
        return dict(suite=self.suite['suite'], run=self.run, request=mark(self.request), submissions=len(self.submissions),
                    missing=len(self.tasks) - len(self.submissions), **{s: counts[s] for s in SUBMISSION_STATES},
                    unchanged_input=sorted(i for i, v in self.submissions.items() if v['unchanged_input']),
                    candidates={i: v['source_sha256'] for i, v in sorted(self.submissions.items()) if v['state'] == 'delivered'})

    def score(self, store=None, pin=None):
        check((store is None) == (pin is None), 'supply evaluator store and trusted digest together')
        measured = {}
        if store is not None:
            raw = read(store / 'manifest.json')
            check(digest(pin) and sha(raw) == pin, 'evaluator manifest does not match the trusted digest')
            doc = parse(raw)
            fields(doc, ('schema', 'suite', 'run', 'request', 'observations', 'nonce', 'tools'), 'evaluator manifest fields')
            check(doc['schema'] == SCHEMA_STORE and digest(doc['nonce']), 'measurement version or execution id')
            check(doc['tools'] == self.suite['tools'], 'evaluator version')
            check((doc['suite'], doc['run'], doc['request']) == (self.measurement_suite, self.run, mark(self.request)),
                  'evaluator manifest belongs to another suite, run or request')
            check(type(doc['observations']) is list, 'observations')
            seen = set()
            for row in doc['observations']:
                fields(row, ('id', 'trial', 'source', 'contract', 'binding', 'measurement'), 'observation fields')
                i = row['id']
                check(i in self.submissions and self.submissions[i]['state'] == 'delivered' and i not in measured,
                      'unrequested or repeated measurement')
                sub, task = self.submissions[i], self.tasks[i]
                check(row['trial'] == sub['trial'] and row['source'] == sub['source_sha256'] and row['contract'] == task['contract'],
                      'measurement of another candidate or contract')
                check(row['binding'] == mark(task['requirements']), 'measurement of another requirement set')
                try:
                    bind(row['measurement'], task, sub, self.held[i], doc['nonce'], seen)
                except ValueError as exc:
                    raise ValueError('rejected measurement for %s: %s' % (i, exc)) from None
                measured[i] = row['measurement']
        purpose = self.suite['purpose']
        results = {i: task_result(t, self.held[i], self.submissions.get(i), measured.get(i), purpose) for i, t in self.tasks.items()}
        classes = {i: h['evidence_class'] for i, h in self.held.items()}
        return dict(schema='miragent-miri-407-score/1', purpose=purpose, suite=self.suite['suite'], run=self.run,
                    request=mark(self.request), store=pin, **aggregate(results, self.groups),
                    by_evidence={s: aggregate({i: r for i, r in results.items() if classes[i] == s},
                                              self.groups) for s in sorted(set(classes.values()))},
                    results=[dict(id=i, group=self.groups[i], evidence_class=classes[i], **results[i],
                                  trial=(self.submissions.get(i) or {}).get('trial')) for i in sorted(results)])
