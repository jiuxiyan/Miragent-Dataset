"""Read only commit and object metadata from existing maintenance archives.
An index prefix from a patch is a lead, never proof of authorship, application or behavior.
"""
from core import *
from catalog import archives
from hashlib import sha1
import tarfile, argparse
from pathlib import PurePosixPath

FROM=re.compile(rb'^From ([0-9a-f]{40}) ')
HEADER=re.compile(rb'^diff --git a/(\S+) b/(\S+)$')
INDEX=re.compile(rb'^index ([0-9a-f]{7,40})\.\.([0-9a-f]{7,40})(?: [0-7]+)?$')

def oid(data):
    return sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()

def headers(b,allowed):
    label=None
    path=None
    for raw in b.splitlines():
        tag=FROM.match(raw)
        if tag:
            label=tag.group(1).decode()
            path=None
        elif raw.startswith(b'diff --git '):
            match=HEADER.fullmatch(raw)
            path=None
            if match and match.group(1)==match.group(2):
                name=PurePosixPath(match.group(1).decode('utf-8','replace'))
                if not name.is_absolute() and '..' not in name.parts and name.suffix=='.rs':
                    path=name.as_posix()
        elif path and label in allowed and raw.startswith(b'index '):
            match=INDEX.fullmatch(raw)
            if match and all(value.strip(b'0') for value in match.groups()):
                yield (label,path,*(x.decode() for x in match.groups()))
            path=None

def manifest(i):
    files={}
    for side,p,h in archives(TASKS[i]):
        require(p.resolve()==p and sha(p.read_bytes())==h,'release archive mismatch')
        items={}
        with tarfile.open(p,'r:gz') as z:
            for f in z:
                if not f.isfile():continue
                a,rel=f.name.split('/',1)
                if not rel.startswith('src/') or not rel.endswith('.rs'):continue
                require(a==p.stem and '..' not in PurePosixPath(rel).parts and rel not in items,'bad source name')
                raw=z.extractfile(f).read()
                items[rel]=(oid(raw),sha(raw))
        reads=[]
        for run in ['a','b']:
            r=load(PRIVATE/'compiler-reads'/run/i/side/'result.json')
            require(r['a_id']==i and r['side']==side and r['env']==fingerprint(load(MAC/'environment.json')),
                    'read scope drift')
            mapping=r['files'] if r['status']=='source_verified' else {}
            reads.append(mapping)
        require(reads[0]==reads[1],'compiler input mismatch')
        files[side]={rel:(g,s,reads[0].get(rel)==s) for rel,(g,s) in items.items()}
    return files

def unique(side,path,prefix):
    candidates=[k for k,(g,_,_) in side.items() if g.startswith(prefix) and
                (k==path or path.endswith('/'+k))]
    return candidates[0] if len(candidates)==1 else None

def assess(i,source):
    ix=original(i)
    tags=set(source['fix_commits'])
    require(all(re.fullmatch('[0-9a-f]{40}',x) for x in tags),'unexpected commit label')
    objects=sorted(set(t['sha256'] for t in ix['members'] if t['sha256']!=EMPTY and 'reference_fix_patch' in t['roles']))
    matches=set()
    headers_seen=set()
    for h in objects:
        data=blob(h)
        headers_seen.update(m.decode() for m in re.findall(rb'(?m)^From ([a-f0-9]{40}) ',data) if m.decode() in tags)
        matches.update(headers(data,tags))
    index=manifest(i)
    exact=set()
    used=set()
    touches_old=set()
    touches_ref=set()
    for stamp,name,a,b in sorted(matches):
        old=unique(index['old'],name,a)
        ref=unique(index['reference'],name,b)
        if old:touches_old.add(old)
        if ref:touches_ref.add(ref)
        if not old or old!=ref:continue
        f0=index['old'][old]
        f1=index['reference'][ref]
        if f0[1]==f1[1]:continue
        exact.add((stamp,old))
        if f0[2] and f1[2]:used.add((stamp,old))
    count=lambda x:len({k for _,k in x})
    pairs=keyed(MAC/'provenance/pairs.csv')[i]
    require(len(tags)==int(pairs['registered_commits']), 'registered commit count')
    state=('read_both' if used else 'both_packages' if exact else 'one_or_more_sides' if touches_old or touches_ref else
           'registered_header' if headers_seen else 'version_only' if not tags else 'no_registered_header')
    return dict(a_id=i,track=ROSTER[i]['track'],group=ROSTER[i]['isolation_group'],registered_commits=len(tags),
        patch_objects=len(objects),registered_headers=len(headers_seen),same_path_indices=len(matches),
        old_linked_files=len(touches_old),reference_linked_files=len(touches_ref),both_linked_files=count(exact),
        both_read_files=count(used),registered_with_read_match=len({s for s,n in used}),declared_reference_vcs=pairs['reference_vcs'],
        status=state,header_set=fingerprint(sorted(matches)),read_match_set=fingerprint(sorted(used)),
        isolated_change=OLD[i]['isolated_change'])

def collect(ids):
    from intake import gate
    src=gate.production()[3]
    return [assess(i,src[i]) for i in ids]

def verify(rows,ids):
    require([r['a_id'] for r in rows]==ids,'wrong stage roster')
    for r in rows:
        i=r['a_id']
        n=lambda f:int(r[f])
        require(r['isolated_change']==OLD[i]['isolated_change'] and r['group']==ROSTER[i]['isolation_group']
            and r['track']==OLD[i]['track'] and n('registered_with_read_match')<=n('registered_headers')<=n('registered_commits')
            and 0<=n('both_read_files')<=n('both_linked_files')<=min(n('old_linked_files'),n('reference_linked_files'))
            and max(n('old_linked_files'),n('reference_linked_files'))<=n('same_path_indices')
            and (r['status']=='read_both')==(n('both_read_files')>0), 'invalid maintenance index '+i)
    return {'cases':len(ids),'states':dict(Counter(q['status']for q in rows)),
        **{k:sum(int(q[k])>0 for q in rows) for k in ['patch_objects','registered_commits','registered_headers','both_linked_files','both_read_files']}}

def phase_ids(n):
    return members(n) if n!=43 else [i for i in ROSTER if ROSTER[i]['track']=='runtime' and i not in members(41)+members(42)]

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--private',action='store_true')
    p.add_argument('--phase',type=int,choices=(41,42,43),required=True)
    p.add_argument('--create',action='store_true')
    args=p.parse_args()
    require(not args.create or args.private,'controlled packet metadata required')
    ids=phase_ids(args.phase)
    rows=collect(ids) if args.private else load(OUT/('P5.'+str(args.phase))/'changes.csv')
    summary=verify(rows,ids)
    output(args.phase,{'changes.csv':table(rows),'change-summary.json':encoded(summary)},args.create)
    print(summary)
