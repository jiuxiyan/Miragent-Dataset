"""A local incident log. Events bind to a specific dataset and never modify its frozen rows."""
import datetime
from pathlib import Path
import json, os
import reader

HOLD={'source_mismatch','receipt_mismatch','wrong_pair','exposure','duplicate'}
NOTE={'build_issue','behavior_question','scope_limit'}
GROUP={'exposure','duplicate'}

def active(rows,events,scope):
    reader.check(reader.is_digest(scope),'unknown scope')
    valid={r['a_id']:r for r in rows}
    reader.check(len(valid)==len(rows),'duplicated rows')
    open_cases={}
    last=scope
    previous=None
    for pos,e in enumerate(events,1):
        reader.check(set(e)=={'a_id','scope','at','action','reason','reference','sequence','previous','id'} and
            e['scope']==scope and e['previous']==last and type(e['sequence'])is int and e['sequence']==pos and
            e['a_id']in valid and e['id']==reader.digest(reader.packed({k:v for k,v in e.items() if k!='id'})),
            'malformed incident or different release')
        instant=datetime.datetime.fromisoformat(e['at'])
        reader.check(instant.utcoffset()==datetime.timedelta(0) and (previous is None or previous<=instant),
                     'nonchronological incident')
        previous=instant
        last=e['id']
        key=(e['a_id'],e['reason'])
        if e['action']=='report':
            reader.check(e['reference']=='' and e['reason']in HOLD|NOTE and key not in open_cases,'bad or duplicate report')
            open_cases[key]=e
        else:
            reader.check(e['action']=='resolve' and key in open_cases and e['reference']==open_cases[key]['id'],
                         'resolution must reference an open report')
            del open_cases[key]
    suspended=set()
    for i,why in open_cases:
        if why in GROUP:
            suspended.update(r['a_id']for r in rows if r['isolation_group']==valid[i]['isolation_group'])
        elif why in HOLD:
            suspended.add(i)
    usable=[r for r in rows if r['a_id']not in suspended]
    return usable,dict(open_reports=list(open_cases.values()),suspended=sorted(suspended),events=len(events),
                       head=last,active=len(usable))

def read_file(path):
    if path is None:
        return []
    path=Path(path)
    reader.check(path.suffix=='.jsonl' and not path.is_symlink(),'expected a local JSONL incident file')
    if not path.exists():
        return []
    reader.check(path.is_file() and path.stat().st_size<16*1024*1024,'invalid log')
    raw=path.read_bytes()
    events=[json.loads(row)for row in raw.splitlines()]
    reader.check(raw==reader.jsonl(events),'truncated or noncanonical event')
    return events

def make(rows,events,scope,case=None,reason=None,resolve=None):
    _,state=active(rows,events,scope)
    if resolve:
        reader.check(not case and not reason and reader.is_digest(resolve),'give the report id to resolve')
        refs=[r for r in state['open_reports']if r['id']==resolve]
        reader.check(len(refs)==1,'unknown or already resolved report')
        case,reason=refs[0]['a_id'],refs[0]['reason']
    v=dict(sequence=len(events)+1,previous=state['head'],a_id=case,reason=reason,action='resolve'if resolve else 'report',
           reference=resolve or '',scope=scope,at=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='microseconds'))
    v['id']=reader.digest(reader.packed(v))
    active(rows,events+[v],scope)
    return v

def write(rows,path,scope,case=None,reason=None,resolve=None):
    """On macOS and Linux, serialize concurrent writers and publish by atomic rename."""
    import fcntl, tempfile
    path=Path(path).absolute()
    reader.check(path.suffix=='.jsonl'and not path.is_symlink() and path.parent.is_dir(),'invalid log location')
    lockfile=path.with_name('.'+path.name+'.lock')
    fd=os.open(lockfile,os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW,0o600)
    try:
        fcntl.flock(fd,fcntl.LOCK_EX)
        events=read_file(path)
        item=make(rows,events,scope,case,reason,resolve)
        updated=events+[item]
        raw=reader.jsonl(updated)
        reader.check(len(raw)<16*1024*1024,'rotate incident log with a new release')
        with tempfile.TemporaryDirectory(dir=path.parent)as work:
            dest=Path(work)/'log'
            with dest.open('xb')as stream:
                os.chmod(dest,0o600)
                stream.write(raw)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(dest,path)
        _,state=active(rows,read_file(path),scope)
        reader.check(state['head']==item['id'],'stale writer')
        return item,state
    finally:
        os.close(fd)
