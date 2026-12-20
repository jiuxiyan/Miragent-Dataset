"""Read-only three-way archival comparison. Requires both complete releases. No patch application."""
from register import *
from intake import gate
from catalog import archives
from change_links import manifest,unique,oid,HEADER,INDEX,FROM
from pathlib import PurePosixPath
import tarfile
PRIOR_LINKS=keyed([r for phase in (41,42,43)for r in load(OUT/f'P5.{phase}/changes.csv')],ids=set(IDS)-set(cohort(50)))
RANGE=re.compile(rb'^@@ -(\d{1,9})(?:,(\d{1,9}))? \+(\d{1,9})(?:,(\d{1,9}))? @@(?:[^\\\n]*)\n?$')
NO_EOL=b'\\ No newline at end of file'
PHASES=range(51,58)

def lines(data):
    rows=data.split(b'\n')
    return [s+b'\n'for s in rows[:-1]]+([rows[-1]] if rows[-1]else [])

def identical_outside(a,b,segment):
    """Check supplied bytes at exact recorded offsets on BOTH sides. Accept no shifts, fuzz or unknown body."""
    aa,bb=lines(a),lines(b)
    left=right=0
    edits=parts=0
    pos=0
    while pos<len(segment)and not segment[pos].startswith(b'@@'):
        if segment[pos].startswith((b'GIT binary patch',b'Binary files',b'rename ',b'copy ',b'deleted file',b'new file')):return False
        pos+=1
    while pos<len(segment):
        if segment[pos] in (b'\n',b'-- \n',b'-- '):break
        m=RANGE.fullmatch(segment[pos])
        if m is None:return False
        x,l,y,r=m.groups()
        l=int(l or b'1');r=int(r or b'1')
        x=int(x)-bool(l);y=int(y)-bool(r)
        if x<left or y<right or x+l>len(aa) or y+r>len(bb) or aa[left:x]!=bb[right:y]:return False
        left=x;right=y
        pos+=1;parts+=1
        while left<x+l or right<y+r:
            if pos>=len(segment):return False
            line=segment[pos];pos+=1
            tag,value=line[:1],line[1:]
            if tag not in (b' ',b'+',b'-'):return False
            if pos<len(segment)and segment[pos].rstrip(b'\n')==NO_EOL:
                if not value.endswith(b'\n'):return False
                value=value[:-1];pos+=1
            if tag!=b'+':
                if left>=x+l or aa[left]!=value:return False
                left+=1
            if tag!=b'-':
                if right>=y+r or bb[right]!=value:return False
                right+=1
            edits+=int(tag!=b' ')
        if left!=x+l or right!=y+r:return False
    trailer=[s.rstrip(b'\n') for s in segment[pos:] if s.strip()]
    if trailer and not (trailer[0]==b'-- ' and len(trailer)<=2 and
                         (len(trailer)==1 or re.fullmatch(rb'[0-9][0-9A-Za-z.()+_-]*',trailer[1]))):return False
    return parts>0 and edits>0 and aa[left:]==bb[right:] and a!=b

def segments(data,tags):
    body=lines(data)
    splits=[j for j,v in enumerate(body)if v.startswith(b'diff --git ') or FROM.match(v)]+[len(body)]
    tag=None
    for start,end in zip(splits,splits[1:]):
        first=body[start].rstrip(b'\n')
        stamp=FROM.match(first)
        if stamp:
            tag=stamp.group(1).decode()
            continue
        path=HEADER.fullmatch(first)
        if tag not in tags or not path or path.group(1)!=path.group(2):continue
        name=PurePosixPath(path.group(1).decode('utf-8','replace'))
        if name.is_absolute()or '..'in name.parts or name.suffix!='.rs':continue
        section=body[start+1:end]
        for pos,line in enumerate(section):
            if line.startswith(b'@@'):break
            m=INDEX.fullmatch(line.rstrip(b'\n'))
            if m:
                if all(s.strip(b'0')for s in m.groups()):
                    yield tag,name.as_posix(),*(s.decode()for s in m.groups()),section[pos+1:]
                break

def recorded(i,multiple):
    locations=manifest(i)
    files=defaultdict(dict)
    for side,path,h in archives(TASKS[i]):
        require(sha(original_bytes(path))==h,'archive integrity changed')
        with tarfile.open(path,'r:gz')as pkg:
            for member in pkg:
                if not member.isfile():continue
                parent,name=member.name.split('/',1)
                if name not in locations[side]:continue
                raw=pkg.extractfile(member).read()
                require(parent==path.stem and name not in files[side]and
                       locations[side][name][:2]==(oid(raw),sha(raw)),'archive identity mismatch')
                files[side][name]=raw
        require(set(files[side])==set(locations[side]),'missing source member')
    a=files['old'];b=files['reference']
    altered={n for n in set(a)|set(b)if a.get(n)!=b.get(n)}
    paired=altered&set(a)&set(b)
    consumed={n for n in paired if all(locations[s][n][2]for s in ('old','reference'))}
    indexes=defaultdict(set)
    matched=defaultdict(set)
    hashes={m['sha256']for m in original(i)['members']if m['sha256']!=EMPTY and 'reference_fix_patch'in m['roles']}
    proof=set()
    for h in sorted(hashes):
        for tag,path,o,v,segment in segments(blob(h),multiple):
            n=unique(locations['old'],path,o)
            if not n or n!=unique(locations['reference'],path,v)or n not in paired:continue
            indexes[n].add(tag)
            if identical_outside(a[n],b[n],segment):
                matched[n].add(tag)
                proof.add((h,tag,n,sha(a[n]),sha(b[n])))
    prior=PRIOR_LINKS[i]
    require(len(multiple)==int(prior['registered_commits'])and len(indexes)==int(prior['both_linked_files'])
        and len(consumed&indexes.keys())==int(prior['both_read_files']),'registered link drift '+i)
    complete=bool(altered and matched.keys()==altered)
    common=set.intersection(*(s for s in matched.values())) if complete else set()
    return dict(a_id=i,batch=state(i),registered_commits=len(multiple),archive_objects=len(hashes),
        src_rs_changed=len(altered),same_path_changes=len(paired),added_or_removed=len(altered-paired),
        paired_index_paths=len(indexes),exact_files=len(matched),read_on_both=len(consumed&matched.keys()),
        uncovered_files=len(altered-matched.keys()),common_record_count=len(common),
        footprint=fingerprint(sorted(proof)),delta_fingerprint=fingerprint(sorted(
            (n,sha(a[n])if n in a else '',sha(b[n])if n in b else '')for n in altered)),
        archival_scope=('same_record_full'if common else 'combined_full'if complete else 'partial'
                      if matched else 'no_exact'if altered else 'no_src_rs_difference'),
        calibrated=False,formal_credit=0)

def inspect(phase):
    refs=gate.production()[3]
    return [recorded(i,set(refs[i]['fix_commits']))for i in cohort(phase)]

def render(phase,rows):
    require([r['a_id']for r in rows]==cohort(phase),'batch mismatch')
    stats=Counter()
    exact_ids=[];full_ids=[];read_ids=[]
    for r in rows:
        i=r['a_id'];t=PRIOR_LINKS[i]
        changed,same,other,paired,exact,read,left,common=(int(r[k])for k in
             ('src_rs_changed','same_path_changes','added_or_removed','paired_index_paths','exact_files',
              'read_on_both','uncovered_files','common_record_count'))
        require(r['batch']==state(i)and str(r['registered_commits'])==t['registered_commits']and
            str(r['archive_objects'])==t['patch_objects']and str(paired)==t['both_linked_files']and
            0<=read<=int(t['both_read_files'])and 0<=read<=exact<=paired<=same<=changed and
            changed==same+other==left+exact and 0<=common<=int(t['registered_commits'])and
            (not common or changed==exact>0) and str(r['calibrated'])=='False' and int(r['formal_credit'])==0,
            'overclaimed file coverage')
        label=('same_record_full'if common else 'combined_full'if changed and changed==exact else 'partial'
               if exact else 'no_exact'if changed else 'no_src_rs_difference')
        require(r['archival_scope']==label and (r['footprint']!=fingerprint([]))==bool(exact),'wrong archival label')
        stats[label]+=1
        if exact:exact_ids.append(i)
        if common:full_ids.append(i)
        if read:read_ids.append(i)
    result=dict(phase='P5.'+str(phase),cases=len(rows),classes=dict(stats),same_record_full=full_ids,
           exact_cases=exact_ids,matching_input_cases=read_ids,exact_files=sum(int(r['exact_files'])for r in rows),
           paired_read_files=sum(int(r['read_on_both'])for r in rows),calibrated=0,generated_code=0,executions=0)
    return {'release-check.csv':table(rows),'release-check.json':encoded(result)}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--private',action='store_true')
    p.add_argument('--create',action='store_true')
    p.add_argument('--phase',type=int,choices=PHASES,required=True)
    a=p.parse_args()
    require(not a.create or a.private,'controlled originals required')
    rows=inspect(a.phase)if a.private else view(a.phase,'release-check.csv')
    save(a.phase,render(a.phase,rows),a.create)
    print(view(a.phase,'release-check.json'))
