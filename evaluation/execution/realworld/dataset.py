"""Portable offline reader, activation, comparison and local incident handling for Miragent v1.0."""
from pathlib import Path
import argparse, csv, io, json, os, sqlite3, sys, tempfile
from collections import Counter
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from reader import check,digest,packed,is_digest,jsonl,validate as core_validate,validate_all,summary as core_summary
import feedback

VERSION='v1.0'
SCOPE='miragent-realworld-1'
SERIES='miragent-positive-release-1'
PROTOCOL='miragent-ordinary-v1'
BASIS=('run_logs','diagnostic_reports','functional_tests','fixed_arm_records','audit_records')
ADDED={'normal','materials','frozen_sha256'}
FILES={'admitted.jsonl','normal.csv','internal_technical.csv','hold.csv','groups.csv','status.zh.csv',
       'attempts.csv','endpoints.csv','acceptance.csv','history.csv','feedback.csv','summary.json'}
PROFILE_ZH={'main':'主配置','public_control':'主配置公开对照','narrow_control':'主配置局部对照',
            'original_lock':'原工程锁','earlier_compiler':'2025 工具链','prior_native':'原生配置',
            'adjusted_lock':'补充依赖锁','registry_release':'注册表发行包',
            'historical_llvm':'2021 工具链与 LLVM','historical_llvm_box':'2021 工具链、LLVM 与装箱特性'}
def fixed(row):
    return digest(packed({k:v for k,v in row.items()if k!='frozen_sha256'}))

def original(row):
    return {k:v for k,v in row.items()if k not in ADDED}

def parse_table(raw):
    table=csv.DictReader(io.StringIO(raw.decode('utf-8-sig'),newline=''))
    check(table.fieldnames and len(set(table.fieldnames))==len(table.fieldnames),'duplicate column')
    rows=list(table)
    check(all(None not in r and None not in r.values() for r in rows),'truncated table')
    return rows

def validate_row(row):
    r=core_validate(original(row))
    check(fixed(row)==row['frozen_sha256'],'frozen row has changed')
    z=row['normal']
    h=row['materials']
    check(set(h)==set(BASIS)|{'role_set'}and is_digest(h['role_set'])and
          all(type(h[k])is int and h[k]>=0 for k in BASIS),'material role inventory')
    check(z['scope']==PROTOCOL and z['profile']in PROFILE_ZH and z['observation'].strip() and
          z['coverage'] in ('normal','limited','prior_public','prior_public_adapter') and
          is_digest(z['client']) and is_digest(z['pair_proof']) and is_digest(z['expected_native']) and
          z['agreement'] in ('exact','driver_only') and type(z['attempt_pairs'])is int and z['attempt_pairs']>0 and
          z['eligible']is True and type(z['adapter'])is str and
          z['behavior_review']==('behavior_review'in r['risks']),'unverified control')
    check(set(z['endpoints'])=={'old','reference'},'operational pair')
    for s in ('old','reference'):
        q=z['endpoints'][s]
        check(q['archive']==r['endpoints'][s]['archive']and q['result']=='match' and
              q['observed']==z['expected_native'] and all(is_digest(q[k])for k in
              ('lock','graph','environment','selected','acceptance')) and q['acceptance']!=q['selected'] and
              q['adapter']==(z['adapter']if s=='reference'else ''),'unbound acceptance')
    check(z['endpoints']['old']['environment']==z['endpoints']['reference']['environment'] and
          ((z['agreement']=='driver_only')==(row['primary']=='ordinary_difference')),'different normal comparison')
    return row

def parse(raw):
    rows=[validate_row(json.loads(b)) for b in raw.split(b'\n')if b]
    check(jsonl(rows)==raw and rows,'noncanonical or empty release')
    validate_all(rows)
    receipts=[q[k]for r in rows for q in r['normal']['endpoints'].values()for k in ('selected','acceptance')]
    check(len(set(receipts))==len(receipts) and len({v['normal']['client']for v in rows})==len(rows),
          'duplicate receipt or shared client')
    return rows

def summarise(rows):
    primary=core_summary(rows)
    ordinary=[r['normal']for r in rows]
    return dict(scope=SCOPE,version=VERSION,admitted=len(rows),original_pool=120,
        unique_groups=primary['groups'],distinct_crates=primary['crates'],distinct_release_pairs=primary['package_pairs'],
        tracks=dict(Counter(r['track']for r in rows)),origins=dict(Counter(r['source_kind']for r in rows)),
        verified_original_entries=sum(r['bound_entries']for r in rows),
        normal_pairs=sum(r['eligible']for r in ordinary),
        acceptance_matches=sum(e['result']=='match'for r in ordinary for e in r['endpoints'].values()),
        initial_build_blocked=primary['blocked'],profiles=dict(Counter(r['profile']for r in ordinary)),
        raw_equality=sum(r['agreement']=='exact'for r in ordinary),
        verified_prefix=sum(r['agreement']=='driver_only'for r in ordinary),
        limited=sum(r['coverage']=='limited'for r in ordinary),adapters=sum(bool(r['adapter'])for r in ordinary),
        behavior_review=sum(r['behavior_review']for r in ordinary),
        visibility_complete=sum(r['review_files']>0 for r in rows),model_released=0,
        material_cases={k:sum(r['materials'][k]>0 for r in rows)for k in BASIS},
        four_roles=sum(all(r['materials'][k]>0 for k in BASIS[:4])for r in rows),
        internal_technical=primary['internal_technical'],independent_approved=primary['independent_approval'],
        method_runs=0,repair_rate=None)

def compare_observations(rows,observed):
    selected={r['a_id']:r for r in rows}
    seen=set()
    receipts=set()
    count=Counter()
    complete=Counter()
    per_case=Counter()
    errors=[]
    for v in observed:
        i,s=v['a_id'],v['side']
        check(i in selected and s in ('old','reference')and (i,s)not in seen,'unselected or duplicate observation')
        seen.add((i,s))
        z=selected[i]['normal']
        e=z['endpoints'][s]
        check(v['protocol']==PROTOCOL and v['selected']==e['selected'] and v['client']==z['client'] and
              v['pair_proof']==z['pair_proof']and v['expected_native']==z['expected_native']and
              v['profile']==z['profile']and all(v[k]==e[k] for k in ('environment','archive','lock')) and
              is_digest(v['receipt'])and v['receipt'] not in receipts and v['receipt']!=e['selected'],
              'input, profile or receipt does not match '+i)
        receipts.add(v['receipt'])
        label=v['outcome']
        check(label in ('match','output_changed','timeout','dependency_blocked','build_or_run_blocked'),'unknown outcome')
        if label in ('match','output_changed'):
            check(is_digest(v['observed'])and (v['observed']==z['expected_native'])==(label=='match'),
                  'inconsistent observation')
        count[label]+=1
        complete[i]+=1
        per_case[i]+=label=='match'
        if label!='match':
            errors.append(dict(a_id=i,side=s,reason=label))
    check(seen,'no observations')
    return dict(scope=PROTOCOL,selected_cases=len(rows),reported_endpoints=len(seen),
             reported_pairs=sum(n==2 for n in complete.values()),matching_pairs=sum(n==2 for n in per_case.values()),
             missing_endpoints=2*len(rows)-len(seen),outcomes=dict(count),issues=errors,repair_rate=None)

def get_bytes(path):
    check(not path.is_symlink() and path.is_file() and path.stat().st_size<=16*1024*1024,'missing or indirect file '+path.name)
    return path.read_bytes()

def validate_files(files):
    check(set(files)==FILES,'wrong release files')
    rows=parse(files['admitted.jsonl'])
    check(summarise(rows)==json.loads(files['summary.json']),'changed summary')
    cases={r['a_id']:r for r in rows}
    pool={f'A-{i:03d}'for i in range(1,121)}
    normal=parse_table(files['normal.csv'])
    check([v['a_id']for v in normal]==list(cases) and
          all(v['frozen_sha256']==cases[v['a_id']]['frozen_sha256']and
              v['profile']==cases[v['a_id']]['normal']['profile']and
              v['observation']==cases[v['a_id']]['normal']['observation'] for v in normal),'normal index')
    pending=parse_table(files['hold.csv'])
    check(set(cases)<=pool and len(pending)+len(cases)==120 and
          {r['a_id']for r in pending}==pool-set(cases)and all(r['reason']=='no_original_entry' for r in pending),
          'original ids are not partitioned')
    zh=parse_table(files['status.zh.csv'])
    check([r['原编号']for r in zh]==sorted(pool)and all(r['数据准入']==(
        '已准入'if r['原编号'] in cases else '待补原件')for r in zh),'incorrect public register')
    groups=parse_table(files['groups.csv'])
    members=[i for g in groups for i in g['original_members'].split()]
    check(sorted(members)==sorted(pool) and len({g['isolation_group']for g in groups})==len(groups),
          'group membership')
    for g in groups:
        ids=g['original_members'].split()
        check(g['admitted_members'].split()==[i for i in ids if i in cases]and
              all(cases[i]['group_members']==ids and cases[i]['isolation_group']==g['isolation_group']
                  for i in ids if i in cases),'split group')
    technical=parse_table(files['internal_technical.csv'])
    check([a['a_id']for a in technical]==[r['a_id']for r in rows if r['internal_technical']] and all(
          r['scope']=='internal_technical'and r['basis']==cases[r['a_id']]['score_basis']and
          int(r['required'])==cases[r['a_id']]['scoring_checks']and r['independent_approval']=='False'
          for r in technical),'technical scope')
    obs=parse_table(files['acceptance.csv'])
    check(compare_observations(rows,obs)['matching_pairs']==len(rows)and all(
        v['receipt']==cases[v['a_id']]['normal']['endpoints'][v['side']]['acceptance']for v in obs),'acceptance observations')
    trials=parse_table(files['attempts.csv'])
    hashes={v['receipt']:v for v in trials}
    check(set(hashes).isdisjoint(r['receipt']for r in obs) and len(trials)==len(hashes)==
          2*sum(r['normal']['attempt_pairs']for r in rows),'duplicate or missing attempt')
    selected=parse_table(files['endpoints.csv'])
    check([(v['a_id'],v['side'])for v in selected]==[(i,s)for i in cases for s in ('old','reference')],
          'missing operational endpoint')
    for v in selected:
        z=cases[v['a_id']]['normal']
        e=z['endpoints'][v['side']]
        check(v['receipt']==e['selected']and v['pair_proof']==z['pair_proof']and v['agreement']==z['agreement']
              and all(v[k]==e[k]for k in ('archive','lock','graph','environment','adapter','observed')) and
              all(v[k]==w for k,w in hashes[v['receipt']].items()),'wrong chosen trial')
    hist=parse_table(files['history.csv'])
    check([r['a_id']for r in hist]==list(cases)and all(
        all(r[k]==str(v)for k,v in cases[r['a_id']]['materials'].items())for r in hist),'role counts')
    issues=parse_table(files['feedback.csv'])
    check({v['receipt']for v in issues}=={k for k,v in hashes.items()if v['outcome'] not in ('ordinary_match','check_pass')}
          and all(x['usable_receipt']==cases[x['a_id']]['normal']['endpoints'][x['side']]['selected']
                  for x in issues),'lost feedback')
    return rows

def open_release(root=ROOT):
    root=Path(root)
    pointer=json.loads(get_bytes(root/'CURRENT.json'))
    check(set(pointer)=={'scope','version','manifest_sha256'} and pointer['scope']==SCOPE and
          pointer['version']==VERSION,'unexpected release')
    base=root/'releases'/VERSION
    check(not base.is_symlink()and not base.parent.is_symlink(),'redirected release')
    raw=get_bytes(base/'manifest.json')
    scope=digest(raw)
    check(scope==pointer['manifest_sha256'],'wrong version digest')
    info=json.loads(raw)
    check(info['schema']==SERIES and info['scope']==SCOPE and info['version']==VERSION and
          set(info['files'])==FILES,'wrong release scheme')
    files={k:get_bytes(base/k)for k in FILES}
    check({k:digest(b)for k,b in files.items()}==info['files'],'a frozen file changed')
    return validate_files(files),scope,base

def active_rows(root=ROOT,ledger=None):
    rows,scope,_=open_release(root)
    if ledger is not None:
        check(Path(ledger).is_file(),'incident log not found')
    return feedback.active(rows,feedback.read_file(ledger),scope)

def create_db(db,rows):
    db.execute('PRAGMA foreign_keys=ON')
    db.executescript("""
    CREATE TABLE cases(a_id TEXT PRIMARY KEY,case_id TEXT UNIQUE NOT NULL,crate TEXT NOT NULL,track TEXT NOT NULL,
      isolation_group TEXT NOT NULL,source_kind TEXT NOT NULL,first_result TEXT NOT NULL,profile TEXT NOT NULL,
      observation TEXT NOT NULL,coverage TEXT NOT NULL,adapter TEXT NOT NULL,behavior_review INTEGER NOT NULL,
      internal_technical INTEGER NOT NULL,independent_approved INTEGER NOT NULL,record_sha256 TEXT UNIQUE NOT NULL,
      record_json TEXT NOT NULL);
    CREATE TABLE endpoints(a_id TEXT REFERENCES cases,side TEXT CHECK(side IN ('old','reference')),
      version TEXT NOT NULL,archive TEXT NOT NULL,lock_sha256 TEXT NOT NULL,environment TEXT NOT NULL,
      client_sha256 TEXT NOT NULL,observed_sha256 TEXT NOT NULL,selection_sha256 TEXT UNIQUE NOT NULL,
      acceptance_sha256 TEXT UNIQUE NOT NULL,result TEXT NOT NULL,PRIMARY KEY(a_id,side));
    CREATE TABLE materials(a_id TEXT PRIMARY KEY REFERENCES cases,run_logs INTEGER NOT NULL,
      diagnostic_reports INTEGER NOT NULL,functional_tests INTEGER NOT NULL,fixed_arm_records INTEGER NOT NULL,
      audit_records INTEGER NOT NULL);
    CREATE TABLE risks(a_id TEXT REFERENCES cases,reason TEXT NOT NULL,PRIMARY KEY(a_id,reason));
    CREATE INDEX grouped ON cases(isolation_group);
    CREATE VIEW normal_regression AS
      SELECT c.a_id,c.crate,c.isolation_group,c.track,o.version AS old_version,n.version AS reference_version,
             c.profile,c.observation,c.coverage,c.adapter,c.behavior_review,c.internal_technical
      FROM cases c JOIN endpoints o USING(a_id) JOIN endpoints n USING(a_id)
      WHERE o.side='old' AND n.side='reference' AND o.result='match' AND n.result='match';
    CREATE VIEW internal_technical AS SELECT * FROM normal_regression WHERE internal_technical=1;
    CREATE VIEW four_historical_roles AS SELECT c.a_id,c.crate,c.isolation_group,c.track FROM cases c
      JOIN materials m USING(a_id) WHERE m.run_logs>0 AND m.diagnostic_reports>0
                     AND m.functional_tests>0 AND m.fixed_arm_records>0;
    """)
    with db:
        for r in rows:
            i=r['a_id']
            z=r['normal']
            db.execute('INSERT INTO cases VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                (i,r['case_id'],r['crate'],r['track'],r['isolation_group'],r['source_kind'],r['primary'],
                 z['profile'],z['observation'],z['coverage'],z['adapter'],z['behavior_review'],
                 r['internal_technical'],r['independent_approval'],r['frozen_sha256'],packed(r).decode()))
            for s,e in z['endpoints'].items():
                db.execute('INSERT INTO endpoints VALUES(?,?,?,?,?,?,?,?,?,?,?)',
                    (i,s,r['endpoints'][s]['version'],e['archive'],e['lock'],e['environment'],z['client'],
                     e['observed'],e['selected'],e['acceptance'],e['result']))
            db.execute('INSERT INTO materials VALUES(?,?,?,?,?,?)',(i,*(r['materials'][k]for k in BASIS)))
            db.executemany('INSERT INTO risks VALUES(?,?)',[(i,t) for t in r['risks']])
    check(db.execute('PRAGMA integrity_check').fetchall()==[('ok',)]and not db.execute('PRAGMA foreign_key_check').fetchall(),
          'database consistency')
    recovered=[json.loads(v) for v, in db.execute('SELECT record_json FROM cases ORDER BY rowid')]
    check(jsonl(recovered)==jsonl(rows),'round-trip mismatch')
    summary=summarise(rows)
    for view,field in [('normal_regression','normal_pairs'),('internal_technical','internal_technical'),
                       ('four_historical_roles','four_roles')]:
        check(db.execute('SELECT count(*) FROM '+view).fetchone()[0]==summary[field],'SQL count mismatch')
    return summary

def output_new(path,writer):
    path=Path(path)
    check(path.parent.is_dir() and not path.exists()and not path.is_symlink(),'choose a new output path')
    with tempfile.TemporaryDirectory(dir=path.parent)as tmp:
        stage=Path(tmp)/'export'
        writer(stage)
        os.link(stage,path)

def to_sqlite(path,rows):
    def create(f):
        db=sqlite3.connect(f)
        try:
            create_db(db,rows)
        finally:
            db.close()
    output_new(path,create)

def select(rows,track=None,group=None,technical=False,complete_history=False):
    return [r for r in rows if (not track or r['track']==track) and (not group or r['isolation_group']==group)
        and (not technical or r['internal_technical']) and
        (not complete_history or all(r['materials'][k]>0 for k in BASIS[:4]))]

def command():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=ROOT,help='directory containing CURRENT.json')
    p.add_argument('--events',type=Path,help='separate, local incident JSONL')
    cmds=p.add_subparsers(dest='mode',required=True)
    cmds.add_parser('verify')
    show=cmds.add_parser('show')
    show.add_argument('a_id')
    for name in ('list','export'):
        opts=cmds.add_parser(name)
        opts.add_argument('--track',choices=('compile','runtime'))
        opts.add_argument('--group',help='isolation group id')
        opts.add_argument('--technical',action='store_true')
        opts.add_argument('--complete-history',action='store_true')
        if name=='export':
            opts.add_argument('file',type=Path,help='new .sqlite or .jsonl')
    comp=cmds.add_parser('compare')
    comp.add_argument('observations',type=Path,help='ordinary-client observation CSV')
    rep=cmds.add_parser('report')
    rep.add_argument('a_id')
    rep.add_argument('reason',choices=sorted(feedback.HOLD|feedback.NOTE))
    cmds.add_parser('resolve').add_argument('report_id')
    a=p.parse_args()
    rows,scope,folder=open_release(a.root)
    if a.mode in ('report','resolve'):
        check(a.events is not None and folder not in a.events.resolve().parents,'choose an external incident log')
        if a.mode=='report':
            event,state=feedback.write(rows,a.events,scope,a.a_id,a.reason)
        else:
            event,state=feedback.write(rows,a.events,scope,resolve=a.report_id)
        return dict(event=event,state=state)
    check(a.events is None or a.events.is_file(),'incident log not found')
    active,state=feedback.active(rows,feedback.read_file(a.events),scope)
    if a.mode=='verify':
        return dict(version=VERSION,manifest_sha256=scope,frozen=len(rows),active_summary=summarise(active),incidents=state)
    if a.mode=='show':
        records={r['a_id']:r for r in active}
        if a.a_id in state['suspended']:
            return dict(a_id=a.a_id,active=False,reason='local_incident')
        if a.a_id in records:
            return records[a.a_id]
        held={r['a_id']:r for r in parse_table(get_bytes(folder/'hold.csv'))}
        check(a.a_id in held,'unknown original id')
        return dict(**held[a.a_id],active=False)
    if a.mode=='compare':
        return compare_observations(active,parse_table(get_bytes(a.observations)))
    chosen=select(active,a.track,a.group,a.technical,a.complete_history)
    if a.mode=='list':
        return [dict(a_id=r['a_id'],crate=r['crate'],group=r['isolation_group'],track=r['track'],
            observation=r['normal']['observation'],technical=r['internal_technical']) for r in chosen]
    check(chosen and a.file.suffix in ('.jsonl','.sqlite') and folder not in a.file.resolve().parents,
          'empty selection or unsupported destination')
    if a.file.suffix=='.sqlite':
        to_sqlite(a.file,chosen)
    else:
        output_new(a.file,lambda f:f.write_bytes(jsonl(chosen)))
    return dict(exported=len(chosen),file=str(a.file),sha256=digest(get_bytes(a.file)))

if __name__=='__main__':
    try:
        print(json.dumps(command(),sort_keys=True,ensure_ascii=False,indent=2))
    except (OSError,ValueError,KeyError,TypeError,AttributeError,sqlite3.Error)as e:
        sys.exit('Cannot use this dataset: '+str(e))
