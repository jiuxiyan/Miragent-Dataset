"""Consume the real-world accession on Python 3.9+. No Cargo, evidence store or checkout needed."""
import argparse
from collections import Counter
import datetime
import hashlib
import json
from pathlib import Path
import re
import sqlite3

SCOPE='miragent-realworld-1'
SIDES=('old','reference')
FIELDS=('a_id case_id crate track isolation_group group_members collection evidence source_kind projects '
        'unique_entries bound_entries entry_set binding_set index_digest pair_digest historical_kind '
        'registered_targets visibility_digest review_files risks usage model_release admitted '
        'endpoints primary internal_technical scoring_checks score_basis independent_approval row_sha256').split()
E_FIELDS=('version archive source_tree lock graph features pins active_dependencies environment host mode '
          'client expect observed at receipt outcome exit_code loaded prior_build').split()
SUMMARY_FIELDS=('data','runtime','compile','groups','crates','package_pairs','loaded_endpoints','ordinary_match',
                'ordinary_difference','check_pass','blocked','internal_technical','independent_approval')

def check(b,msg):
    if not b:
        raise ValueError(msg)

def packed(row):
    return json.dumps(row,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()

def digest(b):
    return hashlib.sha256(b).hexdigest()

def mark(d):
    return digest(packed({k:v for k,v in d.items() if k!='row_sha256'}))

def jsonl(rows):
    return b''.join(packed(row)+b'\n' for row in rows)

def is_digest(x):
    return type(x) is str and re.fullmatch('[0-9a-f]{64}',x) is not None

def valid_id(i):
    return type(i) is str and re.fullmatch('A-(?:00[1-9]|0[1-9][0-9]|1[01][0-9]|120)',i) is not None

def classification(ends):
    results={ends[s]['outcome'] for s in SIDES}
    if results=={'ordinary_match'}:
        return 'ordinary_match'
    if results=={'check_pass'}:
        return 'check_pass'
    if results<={'ordinary_match','ordinary_difference'}:
        return 'ordinary_difference'
    return 'blocked'

def endpoint(e):
    check(set(e)==set(E_FIELDS) and e['loaded'] is True,'endpoint fields or selected dependencies')
    check(all(is_digest(e[k])for k in ('archive','source_tree','lock','graph','features','pins','client',
          'environment','receipt')), 'invalid endpoint hash')
    check(type(e['active_dependencies']) is int and e['active_dependencies']>=0 and
          e['prior_build'] in ('compile_failed','source_verified') and
          re.fullmatch('[0-9A-Za-z_.+-]+',e['version']) and e['host']=='aarch64-apple-darwin','endpoint identity')
    t=datetime.datetime.fromisoformat(e['at'])
    check(t.utcoffset()==datetime.timedelta(0),'missing UTC date')
    mode=e['mode']
    result=e['outcome']
    if mode=='check':
        check(e['expect']==e['observed']=='' and result in ('check_pass','check_blocked','check_timeout'),
              'check is not a behavior run')
    else:
        check(mode=='ordinary' and is_digest(e['expect']) and result in ('ordinary_match','ordinary_difference',
              'build_blocked','build_timeout','run_blocked','run_timeout'),'unknown experiment')
        check((is_digest(e['observed']) if not result.startswith('build_') else e['observed']==''),
              'ordinary output')
        if result.startswith('ordinary_'):
            check((result=='ordinary_match')==(e['observed']==e['expect']), 'misreported output')
    code=e['exit_code']
    if result.endswith('_timeout'):
        check(code=='timeout','timeout outcome')
    else:
        check(type(code)is int and (code==0)==(result in ('check_pass','ordinary_match','ordinary_difference')),
              'exit code mismatch')

def validate(r):
    check(set(r)==set(FIELDS) and r['row_sha256']==mark(r),'record integrity')
    i=r['a_id']
    check(valid_id(i) and re.fullmatch('[A-Za-z0-9_-]+',r['case_id']) and
          re.fullmatch('[a-zA-Z0-9_-]+',r['crate']) and r['track'] in ('compile','runtime') and
          r['admitted'] is True,'identity')
    group=r['group_members']
    check(type(group)is list and group==sorted(set(group)) and i in group and all(map(valid_id,group)) and
          r['isolation_group'] in group,'invalid group')
    check(r['usage']=='unknown' and r['model_release']=='withheld' and r['independent_approval'] is False,
          'unexpected change of use scope')
    check(type(r['projects']) is int and type(r['bound_entries']) is int and type(r['unique_entries']) is int
          and r['unique_entries']>=r['bound_entries']>0 and
          (r['source_kind']=='project' and r['projects']>0 if i!='A-045' else
           r['source_kind']=='builder_only' and r['projects']==0),'unbound source')
    check(all(is_digest(r[k])for k in ('entry_set','binding_set','index_digest','pair_digest')),'origin')
    check(type(r['review_files'])is int and r['review_files']>=0 and
          (is_digest(r['visibility_digest']) if r['review_files'] else r['visibility_digest']==''),'visibility')
    check(type(r['registered_targets'])is int and r['registered_targets']>=0,'target count')
    check(type(r['risks']) is list and r['risks']==sorted(set(r['risks'])) and 'usage_unknown'in r['risks'],
          'risk disclosure')
    check(type(r['internal_technical'])is bool and type(r['scoring_checks'])is int and
          r['internal_technical']==(r['track']=='compile') and
          (r['scoring_checks']>=3 and is_digest(r['score_basis']) if r['internal_technical'] else
           r['scoring_checks']==0 and r['score_basis']==''),'invalid scoring scope')
    ends=r['endpoints']
    check(set(ends)==set(SIDES),'two releases required')
    for e in ends.values():
        endpoint(e)
    check(all(ends['old'][k]==ends['reference'][k] for k in ('client','mode','expect','host','environment')) and
          all(ends['old'][k]!=ends['reference'][k]for k in ('version','archive','receipt')),'pair mismatch')
    pair={s:[ends[s][k] for k in ('archive','source_tree','graph','lock')] for s in SIDES}
    check(digest(packed(pair))==r['pair_digest'] and r['primary']==classification(ends),'release pair')
    return r

def read(raw):
    check(raw and raw.endswith(b'\n'),'empty or partial file')
    rows=[validate(json.loads(b)) for b in raw.split(b'\n')[:-1]]
    check(jsonl(rows)==raw,'noncanonical or duplicate key')
    return validate_all(rows)

def validate_all(rows):
    for k in ('a_id','case_id','index_digest','entry_set','row_sha256'):
        check(len({r[k]for r in rows})==len(rows),'duplicate '+k)
    check(len({e['receipt']for r in rows for e in r['endpoints'].values()})==2*len(rows),'reused trial')
    groups={}
    for r in rows:
        g=(r['isolation_group'],r['group_members'])
        for member in r['group_members']:
            check(groups.setdefault(member,g)==g,'inconsistent isolation group')
    return rows

def summary(rows):
    counts=Counter(r['primary']for r in rows)
    stats=dict(data=len(rows),runtime=sum(r['track']=='runtime' for r in rows),
               compile=sum(r['track']=='compile'for r in rows),groups=len({r['isolation_group']for r in rows}),
               crates=len({r['crate']for r in rows}),
               package_pairs=len({tuple(r['endpoints'][s]['archive']for s in SIDES)for r in rows}),
               loaded_endpoints=sum(e['loaded'] for r in rows for e in r['endpoints'].values()),
               internal_technical=sum(r['internal_technical']for r in rows),
               independent_approval=sum(r['independent_approval']for r in rows))
    stats.update({k:counts[k]for k in ('ordinary_match','ordinary_difference','check_pass','blocked')})
    return {k:stats[k]for k in SUMMARY_FIELDS}

def database(db,rows):
    """Populate and consume a normalized snapshot. All keys refer to original numbers."""
    db.execute('PRAGMA foreign_keys=ON')
    db.executescript("""
        CREATE TABLE cases(a_id TEXT PRIMARY KEY,case_id TEXT UNIQUE NOT NULL,crate TEXT NOT NULL,
          track TEXT NOT NULL,isolation_group TEXT NOT NULL,primary_result TEXT NOT NULL,
          technical INTEGER NOT NULL CHECK(technical IN(0,1)),record_hash TEXT UNIQUE NOT NULL,record TEXT NOT NULL);
        CREATE TABLE endpoints(a_id TEXT REFERENCES cases,side TEXT CHECK(side IN ('old','reference')),
          version TEXT NOT NULL,archive_sha256 TEXT NOT NULL,lock_sha256 TEXT NOT NULL,graph_sha256 TEXT NOT NULL,
          mode TEXT NOT NULL,outcome TEXT NOT NULL,receipt_sha256 TEXT UNIQUE NOT NULL,PRIMARY KEY(a_id,side));
        CREATE TABLE risks(a_id TEXT REFERENCES cases,risk TEXT NOT NULL,PRIMARY KEY(a_id,risk));
        CREATE VIEW pairs AS SELECT c.a_id,c.crate,c.isolation_group,c.track,o.version AS old_version,
          n.version AS reference_version,o.outcome AS old_result,n.outcome AS reference_result,c.primary_result,c.technical
          FROM cases c JOIN endpoints o USING(a_id) JOIN endpoints n USING(a_id)
          WHERE o.side='old' AND n.side='reference';
        CREATE VIEW internal_technical AS SELECT * FROM pairs WHERE technical=1;
    """)
    with db:
        for r in rows:
            i=r['a_id']
            db.execute('INSERT INTO cases VALUES(?,?,?,?,?,?,?,?,?)',
              (i,r['case_id'],r['crate'],r['track'],r['isolation_group'],r['primary'],
               int(r['internal_technical']),r['row_sha256'],packed(r).decode()))
            for s in SIDES:
                e=r['endpoints'][s]
                db.execute('INSERT INTO endpoints VALUES(?,?,?,?,?,?,?,?,?)',
                  (i,s,e['version'],e['archive'],e['lock'],e['graph'],e['mode'],e['outcome'],e['receipt']))
            db.executemany('INSERT INTO risks VALUES(?,?)',[(i,x) for x in r['risks']])
    check(db.execute('PRAGMA integrity_check').fetchall()==[('ok',)] and
          not db.execute('PRAGMA foreign_key_check').fetchall(),'database corruption')
    check(dict(db.execute('SELECT a_id,primary_result FROM pairs'))=={r['a_id']:r['primary']for r in rows},
          'pair consumption')
    recovered=[json.loads(x) for x, in db.execute('SELECT record FROM cases ORDER BY rowid')]
    check(jsonl(recovered)==jsonl(rows),'record round trip')
    return summary(recovered)

def consume(raw):
    rows=read(raw)
    db=sqlite3.connect(':memory:')
    try:
        stats=database(db,rows)
        check(db.execute('SELECT COUNT(*) FROM internal_technical').fetchone()[0]==stats['internal_technical'],
              'technical selection')
        return stats
    finally:
        db.close()

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('file',type=Path,nargs='+',help='one full JSONL, or ordered non-overlapping additions')
    p.add_argument('--id')
    args=p.parse_args()
    content=b''.join(f.read_bytes()for f in args.file)
    stats=consume(content)
    if args.id:
        results=[r for r in read(content)if r['a_id']==args.id]
        check(len(results)==1,'not in the accession')
        print(json.dumps(results[0],ensure_ascii=False,indent=2))
    else:
        print(json.dumps(stats,ensure_ascii=False,indent=2))
