"""Check all runnable fixtures against the public plan before interpreting any Rust."""
import collections
import re
from pathlib import Path
import native
from common import DATA, ROOT, check, digest, index, mark, packed, read, records, sha, table
from toolchain import BASE, HOST
from release import tree

PROBES = '1128c131188853d8a008383d4be3d4710db7252198cacd52767dcd5184014c6c'


def token(i, kind, name):
    return mark([i, kind, name])


def module_name(kind):
    return '__miragent_heldout_' + ('semantics' if kind == 'inherited' else 'keep')


def test_names(body, kind):
    names = sorted(module_name(kind) + '::' + n for n in
                   re.findall(r'#\[test\]\s*(?:#\[[^\]]+\]\s*)*(?:pub\s+)?fn\s+(\w+)', body))
    check(len(names) == len(set(names)) == body.count('#[test]') > 0, 'test roster')
    return names


def norm_args(args, t, entry):
    xs = ['--sysroot=SYSROOT' if x == '--sysroot=' + str(native.SYSROOT) else x for x in args]
    if '--out-dir' in xs:
        check(xs[xs.index('--out-dir')+1] == 'out', 'output directory')
        xs[xs.index('--out-dir')+1] = 'OUT'
        xs[xs.index(entry)] = t.case['source']
    return xs


def ui_template(t, v):
    args = list(v['arguments'])
    check(args.count(t.case['source']) == 1 and args.count('--sysroot=SYSROOT') == 1, 'official template')
    return args


class Task:
    def __init__(self, case, probe, variants, held):
        self.case = case
        self.id = case['id']
        self.variants = variants
        self.pkg = BASE / 'fixtures' / self.id
        self.cfg = probe
        self.entry = case['entry'].split('/', 1)[1]
        self.held = held
        self.observation = {}

    def cfg_key(self, variant):
        return variant['slot']

    def semantic_target(self):
        target = self.case['target']
        return ['--target', target] if target != HOST else []

    def semantic_features(self, source):
        original = read(DATA / 'upstream' / self.case['source']).decode()
        return sorted(set(native.crate_features(original)) - set(native.crate_features(source)))

    def check_plans(self, required):
        i = self.id
        plans = self.held['plans']
        by_kind = collections.defaultdict(list)
        for p in plans:
            by_kind[p['kind']].append(p)
            check(p['target'] == self.case['target'], 'target ' + i)
        check(list(by_kind) == ['target', 'inherited', 'keep', 'entry', 'behavior'], 'plan order ' + i)
        check(len(by_kind['target']) == len(self.variants), 'target count ' + i)
        for p, v in zip(by_kind['target'], self.variants):
            check(p['slot'] == v['slot'] and p['client'] == mark('fixed-ui')
                  and p['argv'] == sha(packed(ui_template(self, v))), 'target binding ' + i)
        harnesses = {p['runner'] for k in ('inherited', 'keep') for p in by_kind[k]}
        check(len(harnesses) == 1 and harnesses <= {'libtest', 'in-crate'}, 'harness ' + i)
        self.harness, = harnesses
        keep = [dict(name=p['slot'], flags=p['flags']) for p in by_kind['keep']]
        check(keep == self.cfg['keep'], 'keep profiles ' + i)
        for kind in ('inherited', 'keep'):
            path = self.pkg / (kind + '.rs')
            body = read(path)
            required[path] = sha(body)
            names = [token(i, kind, n) for n in test_names(body.decode(), kind)]
            for p in by_kind[kind]:
                args = native.semantic_args(self, p['flags'], self.entry,
                                            test_mode=kind == 'keep', harness=self.harness)
                pts = [] if kind == 'inherited' else [
                    [token(i, kind, o['id']), token(i, kind, module_name(kind) + '::' + o['test'])]
                    for o in self.cfg['checks']]
                check(p['client'] == required[path] and p['tests'] == names and p['points'] == pts
                      and p['argv'] == mark(norm_args(args, self, self.entry)), 'semantic binding ' + i)
        # Some observations branch on the active entry configuration, including
        # behavior probes that share their parameters with the entry rule.
        revisions = {p['slot']: p['revision'] for p in by_kind['entry']}
        for probe in [self.cfg['entry'], *self.cfg['behavior']]:
            params = probe.get('params', {})
            if 'slots' in params:
                check(params['slots'] == revisions, 'entry revision references ' + i)
            if 'additional' in params:
                extra = [slot for slot, revision in revisions.items() if revision == 'with']
                check(extra == ([] if params['additional'] is None else [params['additional']]),
                      'additional entry reference ' + i)
        files = self.cfg['bindings']
        check(all(digest(d) for d in files.values()), 'client commitments ' + i)
        path = BASE / 'rules' / (files['rule.py'] + '.py')
        rule = read(path).decode()
        required[path] = sha(rule.encode())
        check(required[path] == files['rule.py'], 'rule ' + i)
        compile(rule, str(path), 'exec')
        for kind, probes in [('entry', [self.cfg['entry']]), ('behavior', self.cfg['behavior'])]:
            expected = []
            for n, probe in enumerate(probes):
                client = probe['client']
                if client is not None:
                    check(kind == 'behavior' and re.fullmatch('[a-z0-9_]+[.]rs', client), 'client name')
                    path = self.pkg / client
                    required[path] = sha(read(path))
                    check(required[path] == files[client], 'driver ' + i)
                variants = self.variants if kind == 'entry' else keep
                for v in variants:
                    if kind == 'entry':
                        args = ui_template(self, v)
                        args[args.index(self.case['source'])] = self.entry
                        args[args.index('OUT')] = 'out'
                        args[args.index('--sysroot=SYSROOT')] = '--sysroot=' + str(native.SYSROOT)
                        name = v['slot']
                    else:
                        args = ['--sysroot=' + str(native.SYSROOT), '--edition', '2021', '--error-format=json',
                                '-A', 'warnings'] + self.semantic_target() + v['flags'] + [self.entry]
                        name = v['name']
                    slot = mark([i, kind, name, n])
                    test = token(i, kind, 'instrumented')
                    points = [[token(i, kind, o['id']), test] for o in probe['points']]
                    config = dict(probe=dict(probe, kind=kind, profile=name), rule=rule,
                                  rule_sha=files['rule.py'], files=files)
                    expected.append(dict(kind=kind, slot=slot, flags=v['flags'], target=self.case['target'],
                                         revision=v.get('revision'), runner='instrumented', tests=[test],
                                         points=points, sandbox=True, repeat=1 if kind == 'entry' else 3,
                                         client=mark(config), argv=mark(norm_args(args, self, self.entry))))
                    self.observation[slot] = (config, args)
            check(expected == by_kind[kind], 'instrumented plan ' + i + '/' + kind)


def verify(held):
    check(sha(read(BASE / 'probes.jsonl')) == PROBES, 'probe catalog')
    probes = index(records(BASE / 'probes.jsonl'))
    cases = index(table(DATA / 'index.csv'))
    variants = index(records(DATA / 'configurations.jsonl'), 'slot')
    check(list(probes) == [h['id'] for h in held] == sorted(cases), 'probe roster')
    tasks, required = {}, {}
    for h in held:
        i = h['id']
        case = cases[i]
        task = Task(case, probes[i], [variants[s] for s in case['ui_slots'].split('|')], h)
        task.check_plans(required)
        tasks[i] = task
    for folder in ('fixtures', 'rules'):
        path = BASE / folder
        expected = {k.relative_to(path).as_posix(): v for k, v in required.items() if path in k.parents}
        check(tree(path) == expected, 'missing or unexpected ' + folder)
    return tasks
