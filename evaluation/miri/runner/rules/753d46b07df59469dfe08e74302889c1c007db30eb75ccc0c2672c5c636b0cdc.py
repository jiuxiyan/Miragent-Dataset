
from v2trace import *
def evaluate(ctx,p):
    writes=[];sizes=[];good=[]
    for r in ctx.rows:
        z=ctx.after(r)
        if not z:continue
        s=r['step']
        if not re.search(r'::write(?:_bytes)?(?:::<.*>)?\(|^\(\*_\d+\) = ',s):continue
        for e in z['access']:
            if e[1]!='write' or e[2]not in r['memory']or e[2]not in z['memory']:continue
            key,o,n=e[2:5]
            b=r['memory'][key][-1];now=z['memory'][key][-1]
            if len(b)<8:continue
            final=next(t['memory'][key][-1]for t in reversed(ctx.rows[z['n']:])if key in t['memory'])
            expected=b[:2*o]+'00'*4+b[2*(o+4):]
            writes.append([key,o,n]);sizes.append(n==4 and o+4<=len(b)//2)
            good.append(now==final==expected)
            ctx.note(r,span=e[2:5],before=b,after=now,final=final,wanted=expected)
    if ctx.kind=='entry':return dict(written=bool(writes))
    return dict(region=bool(sizes)and all(sizes),pattern=bool(good)and all(good))
