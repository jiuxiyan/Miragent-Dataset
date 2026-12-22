
from v2trace import *
def evaluate(ctx,p):
    roots=[];exposed=[];writes=[];live={}
    for r in ctx.rows:
        for k,m in r['memory'].items():
            if m[1]==4 and '?'not in m[-1]:live[k]=integer(m[-1],4,signed=True)
        for loc,(ty,raw)in r['values'].items():
            if ty not in ('&mut i32','*mut i32','*const i32','&i32'):continue
            addr=ptr(r,loc)
            k,off,b=lookup(r,addr)
            if not k or off!=0 or r['memory'][k][1]!=4:continue
            if ty in ('&mut i32','*mut i32')and k not in roots:
                roots.append(k);ctx.note(r,initial=k,value=integer(b,4,signed=True))
            if re.search('::expose_provenance\\((?:copy |move )?'+loc+r'\)',r['step']) or re.search(r'\b'+loc+r' as usize \(PointerExposeProvenance',r['step']):
                exposed.append(k)
        m=re.search(r'^(?:\(\*(_\d+)\) = |_\d+ = .*::write(?:::<i32>)?\((?:copy |move )?(_\d+), )',r['step'])
        if not m:continue
        var=m[1]or m[2];true=local(r,var)[0]
        if true not in ('*mut i32','&mut i32'):continue
        k,off,b=lookup(r,ptr(r,var));z=ctx.after(r)
        if not k or not z:continue
        actual=any(e[1]=='write'and e[2]==k and e[3:5]==[off,4]for e in z['access'])
        mem=z['memory'].get(k)
        if actual and mem:
            wrote=integer(mem[-1][off*2:],4,signed=True)
            writes.append((k,off,wrote))
            ctx.note(r,allocation=k,offset=off,observed=wrote)
    if ctx.kind=='entry':return dict(actual_store=bool(writes))
    owner=exposed[0]if exposed else roots[0]if roots else None
    return dict(owner=bool(writes)and bool(owner)and all(k==owner and o==0 for k,o,v in writes),
                result=bool(writes)and all(v==0 for k,o,v in writes)and live.get(owner)==0)
