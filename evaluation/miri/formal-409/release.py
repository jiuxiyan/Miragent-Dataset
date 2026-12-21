"""v2 public projection. The old tables are immutable evidence of the previous protocol."""
import build
import common
import scoring
from common import HERE, MIRI, check, csvbytes, digest, index, jsonlines, load, mark, packed, read, records, sha, table

ROOT = MIRI / 'review-409'
QUEUE = MIRI / 'remediation-409/queue.csv'
REVISION = 'ed56eac3a2797dc5ca276d10596138decad18c62'
BASE = 'c7b1a7a348efc7179a5ef7d71c1a260403c2d89c'
BASE_FILES = {
    'tasks.jsonl': '07f51a0125cc2bfe5c958c04a8cd7998a57a86dd4b47fb014bd2026a48e63a0a',
    'heldout.jsonl': '8f7cbdf08cb94c0dbc9d7b30409d7b3540490061780cd69cc81c0f838a1e19d9',
    'suite.json': '261e0f19f3afefbd86567b1fc4f0fa65f8ca6b75f03f26d6fd65035d003eaced',
    'requirements.csv': 'c530ac65f6e348a125038e9ce323b40df157375df423c0697448a42dcfd7e2bb',
}
CODE = ('dataset_409.py', 'formal-409/common.py', 'formal-409/build.py', 'formal-409/release.py',
        'formal-409/scoring.py', 'formal-409/verify.py')
SCHEMA = 'miragent-miri-409-suite/2'
REVIEW = 'miragent-miri-409-release/2'


def base_data():
    check(sha(read(QUEUE)) == '068f69b19eef7a7ca30acc533d06539c4758d043fa85711f8a86201b753585de', 'review queue')
    for name, expected in BASE_FILES.items():
        check(sha(read(HERE / name)) == expected, 'historical table changed ' + name)
    q = index(table(QUEUE))
    tasks = index(records(HERE / 'tasks.jsonl'))
    old = index(records(HERE / 'heldout.jsonl'))
    replay = index(records(MIRI / 'replay/receipts.jsonl'), 'configuration')
    check(len(q) == len(tasks) == len(old) == 409 and q.keys() == tasks.keys() == old.keys(), 'roster')
    check(len(replay) == 457 and len({r['input_group'] for r in q.values()}) == 408, 'fixed counts')
    check(sum(int(r['focus_283']) for r in q.values()) == 283, 'priority group')
    return q, tasks, old, replay


def visible_tasks(extensions=None):
    q, tasks, _, _ = base_data()
    if extensions is None:
        extensions = load(ROOT / 'interfaces.json') if (ROOT / 'interfaces.json').is_file() else {}
    check(extensions.keys() <= tasks.keys(), 'interface scope')
    for i, row in tasks.items():
        row['editable'] = [q[i]['entry_path']]
        if i in extensions:
            text = extensions[i]
            check(type(text) is str and text.strip() and len(text) <= 800 and not build.PRIVATE_WORDS.search(text),
                  'invalid public interface')
            row['postcondition'] = text
    return tasks


def tools_record(private_digest):
    check(digest(private_digest), 'controlled tool version')
    return dict(public={name: sha(read(MIRI / name)) for name in CODE},
                controlled=private_digest, environment=sha(read(common.ENVIRONMENT)),
                replay=sha(read(MIRI / 'replay/receipts.jsonl')), queue=sha(read(QUEUE)),
                rules='evidence-2', sandbox='deny-network', repeats=dict(target=1, inherited=1, keep=3, entry=1, behavior=3))


def validate_row(i, row, task, base, q, replay):
    scoring.fields(row, ['id', 'contract', 'entry', 'plans', 'binding', 'original_binding', 'scope', 'evidence_class'],
                   'public semantic fields')
    check(row['original_binding'] == base['binding'] == scoring.unseal(base, 'binding'), 'baseline semantics ' + i)
    check(row['entry'] == task['entry'] == base['entry'] and row['scope'] == task['scope'] == base['scope'], 'entry ' + i)
    check(digest(row['contract']) and row['evidence_class'] in ('structural', 'dual', 'specified', 'interface'), 'contract')
    plans = row['plans']
    for p in plans:
        scoring.fields(p, ('kind', 'slot', 'flags', 'target', 'revision', 'runner', 'tests', 'points', 'sandbox',
                           'repeat', 'client', 'argv'), 'unexpected public execution fields')
        check(p['target'] == q['target'], 'platform ' + i)
    ui = [p for p in plans if p['kind'] == 'target']
    check([p['slot'] for p in ui] == q['ui_slots'].split('|'), 'target order ' + i)
    for original, plan in zip(task['ui'], ui):
        r = replay[plan['slot']]
        check(all(plan[k] == original[k] for k in ('slot', 'revision', 'flags')) and r['id'] == i
              and r['target'] == plan['target'] and r['arguments_sha256'] == plan['argv']
              and r['input_sha256'] == task['input_sha256'] and r['source_sha256'] == task['source_sha256'], 'UI binding ' + i)
    inherited = [p for p in plans if p['kind'] == 'inherited']
    keep = [p for p in plans if p['kind'] == 'keep']
    check([(p['slot'], p['flags'], len(p['tests'])) for p in inherited] ==
          [(p['profile'], p['flags'], p['tests']) for p in base['inherited']], 'inherited profile roster ' + i)
    check([p['slot'] for p in keep] == base['keep']['profiles']
          and all(len(p['tests']) == base['keep']['tests'] for p in keep), 'keep profile roster ' + i)
    check(len({p['runner'] for p in inherited + keep}) == 1, 'runner mismatch ' + i)
    entries = [p for p in plans if p['kind'] == 'entry']
    behavior = [p for p in plans if p['kind'] == 'behavior']
    if row['evidence_class'] != 'structural':
        check(entries and behavior and all(p['runner'] == 'instrumented' for p in entries + behavior),
              'runtime evidence missing ' + i)
        check([(p['revision'], p['flags']) for p in entries] == [(p['revision'], p['flags']) for p in ui],
              'entry configuration coverage ' + i)
        check(len(behavior) % len(keep) == 0 and [p['flags'] for p in behavior] ==
              [p['flags'] for p in keep] * (len(behavior) // len(keep)), 'behavior configuration coverage ' + i)
    else:
        check(not entries and not behavior, 'unregistered runtime evidence ' + i)
    if row['evidence_class'] == 'interface':
        check(task.get('postcondition'), 'missing visible interface ' + i)


def derive(held, versions, admissions, purpose, interfaces):
    check(purpose in ('formal', 'calibration'), 'purpose')
    q, _, old, replay = base_data()
    check(versions == tools_record(versions['controlled']), 'tool or environment changed')
    tasks = visible_tasks(interfaces)
    files, exported = build.method_files(tasks)
    checked, entries = index(held), index(exported)
    check(checked.keys() == q.keys() and admissions.keys() <= q.keys(), 'review membership')
    check(len(files) == 841, 'method file count')
    tasks_v2, requirements = [], []
    for i in sorted(q):
        row, t, visible = checked[i], tasks[i], entries[i]
        validate_row(i, row, t, old[i], q[i], replay)
        entry = visible['entry'].split('/', 1)[1]
        check(visible['editable'] == t['editable'] == [entry], 'editable ' + i)
        support = {'utils/' + name: sha(files[i + '/utils/' + name]) for name in common.SUPPORT} if entry != common.ENTRY else {}
        source_tree = {entry: visible['sha256'], 'REQUIREMENTS.md': visible['constraints'], **support}
        reqs = [dict(kind='target', slot=p['slot'], binding=mark(p)) for p in row['plans'] if p['kind'] == 'target']
        reqs.append(dict(kind='semantic', slot='heldout', binding=row['binding']))
        task = dict(id=i, group=q[i]['input_group'], scope=t['scope'], track=q[i]['track'],
                    contract=row['contract'], input=t['input_sha256'], editable=[entry], support=support,
                    constraints=visible['constraints'], input_tree=mark(source_tree), requirements=reqs, admission=None)
        body = files[i + '/REQUIREMENTS.md'].split(b'\n', 1)[1]
        task['selection_group'] = mark([task['group'], task['input'], sha(body), task['support']])
        scoring.validate_plan(task, row)
        if purpose == 'formal' and i in admissions:
            a = admissions[i]
            scoring.fields(a, ('contract', 'version', 'evidence'), 'admission record')
            check(row['evidence_class'] != 'structural' and a['contract'] == task['contract']
                  and a['version'] == mark([versions, task, row['binding']]) and digest(a['evidence']),
                  'stale admission ' + i)
            task['admission'] = mark(a)
        tasks_v2.append(task)
        for r in reqs:
            requirements.append(dict(id=i, batch=q[i]['batch'], group=task['group'], editable=entry,
                                     target=q[i]['target'], contract=task['contract'], **r))
    check(len(requirements) == 866, 'required slots')
    suite = dict(schema=SCHEMA, purpose=purpose, baseline=BASE, plan=REVISION, tools=mark(versions),
                 inputs=sha(files['inputs.jsonl']), tasks=tasks_v2)
    suite['suite'] = mark(suite)
    return suite, requirements


def project(held, versions, admissions, interfaces):
    suite, req = derive(held, versions, admissions, 'formal', interfaces)
    calibration, _ = derive(held, versions, admissions, 'calibration', interfaces)
    return {'suite.json': packed(suite), 'heldout.jsonl': jsonlines(held), 'versions.json': packed(versions),
            'tasks.jsonl': jsonlines(suite['tasks']), 'requirements.csv': csvbytes(req), 'admission.json': packed(admissions),
            'interfaces.json': packed(interfaces), 'manifest.json': packed(dict(schema=REVIEW, formal=suite['suite'],
                calibration=calibration['suite'], tasks=409, groups=408, ui=457, requirements=866,
                admitted=len(admissions), inputs=suite['inputs'], tools=suite['tools']))}


def release(purpose='formal'):
    versions = load(ROOT / 'versions.json')
    held = records(ROOT / 'heldout.jsonl')
    admissions, interfaces = load(ROOT / 'admission.json'), load(ROOT / 'interfaces.json')
    suite, requirements = derive(held, versions, admissions, purpose, interfaces)
    meta = load(ROOT / 'manifest.json')
    check(suite['suite'] == meta[purpose] and meta['tools'] == suite['tools'], 'release identity')
    check(csvbytes(requirements) == read(ROOT / 'requirements.csv'), 'requirement table differs from suite')
    if purpose == 'formal':
        check(suite == load(ROOT / 'suite.json') and suite['tasks'] == records(ROOT / 'tasks.jsonl'), 'task table differs from suite')
    return suite, held
