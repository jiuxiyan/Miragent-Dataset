"""Read trusted fr-8 measurements. No method, target, client or build execution."""
from collections import defaultdict
from copy import deepcopy
import re

from ..common import series, check, index, mark, sha
from .controls import transcript
from .release import FR7, PIN, fr, registry, sc
from .. import handoff as parent_handoff


def native_route(part):
    """Route by exact build and test identity. Do not pass answers or original streams to a runner."""
    return dict(check_binding=mark(part), arguments=[], **{k: part[k] for k in
                ('client', 'profile', 'environment', 'manifest', 'lock', 'registry', 'build')})


def native_status(part, m, source, storage):
    route = native_route(part)
    if m.get('state') in fr.UNRESOLVED:
        fr.fields(m, 'state report check_binding')
        check(m['check_binding'] == route['check_binding'] and fr.valid(m['report']), 'unbound issue')
        sc.raw_stream(storage, m['report'])
        return m['state']
    fr.fields(m, 'state stage engine checks_intact compiled_tree after_tree code stdout stderr '
              'postcondition ' + ' '.join(route))
    check(m['state'] == 'observed' and m['stage'] in ('build', 'run') and m['engine'] == 'semantic'
          and m['checks_intact'] is True and fr.valid(source) and m['compiled_tree'] == source == m['after_tree']
          and type(m['code']) is int and 0 <= m['code'] <= 255 and type(m['postcondition']) is bool
          and all(m[k] == v for k, v in route.items()), 'invalid native measurement')
    out, err = [sc.raw_stream(storage, m[k]) for k in ('stdout', 'stderr')]
    return native_output(part, m, out, err)


def native_output(part, m, out, err):
    """Process-only classification supports calibration without constructing trial measurements."""
    code = m['code']
    if re.search(rb'(?i)unsupported operation|timed out|could not execute process|could not find .+ in registry|'
                 rb'failed to (?:download|get .+ as a dependency)|no space left on device|internal compiler error|'
                 rb'failed to (?:fetch|update)|out of memory|permission denied', err):
        return 'invalid_measurement'
    if m['stage'] == 'build':
        check(code != 0 and not m['postcondition'], 'inconsistent native build')
        if re.search(rb'(?m)^error(?:\[[^\]]+\])?:', err):
            return 'build_rejected'
        return 'invalid_measurement'
    if code != 0:
        check(not m['postcondition'], 'nonzero process marked successful')
        if code == 71:
            # An actual failed comparison must follow exactly the successfully measured prefix.
            match = re.fullmatch(rb'mismatch\t([1-8])\t[^\t\r\n]+\n', err)
            if not match or int(match[1]) > len(part['checks']):
                return 'invalid_measurement'
            prefix = int(match[1]) - 1
            if prefix:
                try:
                    transcript(0, out, b'', prefix)
                except ValueError:
                    return 'invalid_measurement'
            elif out:
                return 'invalid_measurement'
            return 'behavior_changed'
        return 'program_abort'
    # A truncated observation, unexpected diagnostic or empty comparison proves no functional outcome.
    try:
        transcript(code, out, err, len(part['checks']))
    except ValueError:
        return 'invalid_measurement'
    if sha(out) != part['expected']:
        return 'behavior_changed'
    return 'pass' if m['postcondition'] else 'wrong_result'


def status(parent, held, row, storage):
    """The parent parser is used for all old checks, including each L component."""
    m = row['measurement']
    check(type(m) is dict, 'measurement object required')
    required = fr.validate(parent)
    slot = row['slot']
    check(held['a_id'] == parent['a_id'] == row['a_id'] and slot in required, 'unrelated requirement')
    if slot != 'heldout':
        check(row['binding'] == required[slot]['binding'], 'wrong target')
        return sc.evidence_status(parent, row, storage, current=True)
    b = required[slot]['binding']
    check(row['binding'] == held['binding'] and held['inherited']['binding'] == b, 'wrong semantic binding')
    if m.get('state') in fr.UNRESOLVED:
        return sc.evidence_status(parent, dict(row, binding=b), storage, current=True)
    fr.fields(m, 'state inherited supplements')
    parts = held['supplements']
    check(m['state'] == 'all_of' and type(m['inherited']) is dict and type(m['supplements']) is list
          and len(m['supplements']) == len(parts) > 0 and all(type(v) is dict for v in m['supplements']),
          'incomplete fr-8 evidence')
    inherited = dict(row, measurement=m['inherited'], binding=b)
    outcomes = [sc.evidence_status(parent, inherited, storage, current=True)]
    # Validate every component even after a failure. Unmeasured components prevent a complete score.
    outcomes.extend(native_status(p, x, row['source'], storage) for p, x in zip(parts, m['supplements']))
    if any(x in fr.UNRESOLVED for x in outcomes):
        return 'invalid_measurement'
    return next((x for x in outcomes if x != 'pass'), 'pass')


def rebound(parent_trial, task):
    return fr.seal(dict(task=task['id'], **{k: parent_trial[k] for k in
                        ('role', 'run', 'source', 'selection', 'state')}))


class Round:
    """The parent handles selection and the identical input mask. All external IDs belong to fr-8."""
    def __init__(self, envelope):
        doc, self.held = registry()
        self.tasks = index(doc['tasks'])
        self.parents = index(sc.suite('fr-7'))
        fr.fields(envelope, 'schema suite run submissions')
        check(envelope['suite'] == PIN, 'expected fr-8 history envelope')
        self.inner = dict(envelope, suite=FR7)
        parent_list = list(self.parents.values())
        self.run, self.states = sc.submit(parent_list, self.inner)
        self.bound = {i: rebound(v, self.tasks[i]) for i, v in self.states.items()}
        check(self.request['suite'] == PIN, 'request suite')

    @property
    def request(self):
        return deepcopy(sc.plan(list(self.tasks.values()), self.run, self.bound))

    def changed_cases(self, request):
        """In memory only. Synthetic tests never yield a built or executed patch."""
        request_id = mark(self.request)
        check(mark(request) == request_id, 'not the exact fr-8 prepare output')
        parent_request = sc.plan(list(self.parents.values()), self.run, self.states)
        for entry, changes in parent_handoff.changed_cases(self.inner, parent_request, 'fr-7'):
            i = entry['a_id']
            checks = []
            for q, inherited in zip(self.tasks[i]['requirements'], entry['checks']):
                if q['slot'] == 'heldout':
                    checks.append(dict(q, inherited=inherited,
                                       supplements=[native_route(p) for p in self.held[i]['supplements']]))
                else:
                    check(all(inherited[k] == v for k, v in q.items()), 'changed target route')
                    checks.append(inherited)
            check(len(entry['checks']) == len(checks) == len(self.tasks[i]['requirements'])
                  and self.bound[i]['source'] == entry['source'], 'incomplete delivery')
            yield dict(entry, request=request_id, task=self.tasks[i]['id'], trial=self.bound[i]['id'],
                       checks=checks), changes

    def audit(self, request):
        bindings = []
        for row, edits in self.changed_cases(request):
            sem, = [q for q in row['checks'] if q['slot'] == 'heldout']
            bindings.append(dict(a_id=row['a_id'], trial=row['trial'], source=row['source'],
                                 files=len(edits), required=len(row['checks']), binding=mark(row),
                                 subchecks=len(sem['inherited']['parts']) + len(sem['supplements'])))
        check(len(bindings) == len(self.request['requests']), 'incomplete routing')
        return dict(suite=PIN, verified=len(bindings), request=mark(request), bindings=bindings, executions=0)

    def ingest(self, storage, pin):
        check(storage.resolve() == storage and storage.is_dir() and fr.valid(pin), 'evaluator location or pin')
        raw = sc.input_bytes(storage / 'manifest.json')
        check(sha(raw) == pin, 'wrong evaluator pin')
        doc = sc.read_json(raw)
        fr.fields(doc, 'schema suite run request observations')
        check((doc['schema'], doc['suite'], doc['run'], doc['request']) ==
              (fr.SCHEMA, PIN, self.run, mark(self.request)) and type(doc['observations']) is list,
              'unrelated evaluator manifest')
        seen, measured = set(), defaultdict(list)
        for r in doc['observations']:
            fr.fields(r, 'a_id task trial source slot binding measurement')
            i, slot = r['a_id'], r['slot']
            check(i in self.bound and self.bound[i]['state'] == 'delivered' and (i, slot) not in seen,
                  'unrequested or repeated measurement')
            t, v = self.tasks[i], self.bound[i]
            reqs = index(t['requirements'], 'slot')
            check(slot in reqs and (r['task'], r['trial'], r['source'], r['binding']) ==
                  (t['id'], v['id'], v['source'], reqs[slot]['binding']), 'wrong candidate or requirement')
            seen.add((i, slot))
            parent = self.parents[i]
            outcome = status(parent, self.held[i], r, storage)
            # Only pass a joined slot into the unchanged denominator/missing-data logic.
            measured[i].append(fr.observation(parent, self.states[i], fr.validate(parent)[slot], outcome, mark(r)))
        return measured

    def score(self, storage=None, pin=None):
        check((storage is None) == (pin is None), 'supply evaluator and digest together')
        measured = self.ingest(storage, pin) if storage is not None else {}

        def aggregate(ids):
            parents = [self.parents[i] for i in ids]
            trials = [(self.states[i], measured.get(i, [])) for i in ids if i in self.states]
            return sc.grouped(parents, fr.aggregate(parents, trials, self.run))

        report = aggregate(self.tasks)
        check(report['suite'] == FR7 and report['denominator'] == 119 and report['group_count'] == 111,
              'changed population')
        report.update(suite=PIN, request=mark(self.request), by_source={})
        for r in report['results']:
            i = r['a_id']
            r['trial'] = self.bound[i]['id']
            r['evidence'] = mark([PIN, r['trial'], r['evidence']])
        for prefix in ('A', 'L'):
            group = aggregate([i for i in self.tasks if series(i) == prefix])
            report['by_source'][prefix] = {k: group[k] for k in
                ('denominator', 'fixed', 'failed', 'unresolved', 'rate', 'group_count', 'group_macro_rate')}
        return report
