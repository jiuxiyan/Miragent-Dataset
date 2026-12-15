"""Second syntax check across all old and new held views. Keep amendments separate from the historical trees."""
from core import *
from projections import lexical,root_syntax,project,write_or_check,DEST,REVIEW
import argparse

def syntax(tool,c,files,tree):
    syn=rust=0
    issues=[]
    for n,b in sorted(tree.items()):
        require(n in files and len(files[n])==len(b),'projection changed offsets')
        if lexical(tool,b,b,[])=='parsed':syn+=1
        elif root_syntax(c,files[n],b):rust+=1
        else:issues.append(n)
    return syn,rust,issues

def inventory(d,record):
    require(d.resolve()==d and d.is_dir(),'unsafe input directory')
    tree={p.relative_to(d).as_posix():p.read_bytes() for p in d.rglob('*.rs') if p.is_file() and p.resolve()==p}
    require(fingerprint({n:sha(b) for n,b in tree.items()})==record,'projection integrity failure')
    return tree

def gather(tool,create):
    from visibility import SOURCES,PREV,policy
    init=keyed(REVIEW,ids=IDS)
    delta=keyed(OUT/'P5.43/review.csv')
    rows=[]
    for i in ROSTER:
        before=init[i]
        active=before['method']
        folder={'P5.7':STORE/'p57-visibility','P5.34':PRIVATE/'withheld',
                'P5.36':PRIVATE/'supplemental-review','hold':DEST}[active]
        stamp=before['digest'] if active!='hold' else delta[i]['review_digest']
        if not stamp:continue
        c=SOURCES[i]
        files=dict(policy.old_files(c,PREV[i]))
        tree=inventory(folder/i,stamp)
        syn,rust,bad=syntax(tool,c,files,tree)
        replaced=0
        if bad:
            require(active!='hold','new projection has a syntax issue')
            audit,rebuilt,details=project(i,tool)
            require(rebuilt and set(rebuilt)==set(tree),'an older view needs separate adjudication')
            changed={n for n in rebuilt if rebuilt[n]!=tree[n]}
            require(changed==set(bad),'unexpected amendment scope')
            rebuilt_syn,rebuilt_rust,failed=syntax(tool,c,files,rebuilt)
            require(not failed,'amended projection failed')
            write_or_check(i,rebuilt,create)
            replaced=len(changed)
            effective=audit['review_digest']
        else:
            rebuilt_syn,rebuilt_rust=syn,rust
            effective=stamp
        rows.append(dict(a_id=i,previous=active,review_files=len(tree),input_digest=stamp,
                         earlier_parser_flags=len(bad),revised_files=replaced,
                         current_syn=rebuilt_syn,current_rustc=rebuilt_rust,current_digest=effective,
                         current='revision' if bad else 'additional' if active=='hold' else 'prior',
                         release='withheld'))
    expected={r['a_id']for r in rows if r['current']!='prior'}
    require({f.name for f in DEST.iterdir()}==expected,'unknown review subdirectory')
    return rows

def render(rows):
    base=keyed(REVIEW,ids=IDS)
    delta=keyed(OUT/'P5.43/review.csv')
    expected={i for i,t in base.items() if t['digest']}|{i for i,t in delta.items() if t['review_digest']}
    rebuilt=keyed(rows,ids=expected)
    for i,r in rebuilt.items():
        old=base[i]
        added=old['method']=='hold'
        first=delta[i] if added else old
        require(r['previous']==old['method'] and r['input_digest']==first['review_digest' if added else 'digest']
                and r['release']=='withheld' and int(r['earlier_parser_flags'])==int(r['revised_files'])
                and int(r['review_files'])==int(first['review_files'])==int(r['current_syn'])+int(r['current_rustc'])
                and (int(r['revised_files'])>0)==(r['input_digest']!=r['current_digest'])
                and r['current']==('additional' if added else 'revision' if int(r['revised_files']) else 'prior'),
                'amendment mismatch')
    stats=dict(cases=len(rows),withheld_files=sum(int(r['review_files']) for r in rows),
               revised=sorted(r['a_id'] for r in rows if int(r['revised_files'])),
               previous_unverified_files=sum(int(r['earlier_parser_flags']) for r in rows),
               current_by_parser={k:sum(int(r['current_'+k]) for r in rows) for k in ('syn','rustc')},
               incremental=sum(r['current']=='additional' for r in rows),model_ready=0,formal_change=0)
    require(stats['withheld_files']==load(OUT/'P5.43/review.json')['total_files'],'wrong projection total')
    return {'effective-views.csv':table(rows),'amendments.json':encoded(stats)}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tool',type=Path)
    p.add_argument('--create',action='store_true')
    a=p.parse_args()
    require(not a.create or a.tool,'need syntax tool')
    rows=gather(a.tool.resolve(),a.create) if a.tool else load(OUT/'P5.43/effective-views.csv')
    output(43,render(rows),a.create)
    print(load(OUT/'P5.43/amendments.json'))
