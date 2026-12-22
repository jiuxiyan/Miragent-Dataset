
from v2trace import *
def stores(ctx):
    for r in ctx.rows:
        m=re.search(r'^(?:\(\*(_\d+)\) = |_\d+ = .*::write(?:::<[^()]+>)?\((?:copy |move )?(_\d+), )',r['step'])
        if not m:continue
        s=m[1]or m[2];dest=ptr(r,s);z=ctx.after(r)
        if not z:continue
        k,o,b=lookup(r,dest)
        if not k:continue
        if not any(e[1]=='write'and e[2:5]==[k,o,4]for e in z['access']):continue
        mem=z['memory'].get(k)
        if not mem:continue
        v=integer(mem[-1][o*2:],4)
        ctx.note(r,address=dest,key=k,where=o,stored=v)
        yield r['n'],dest,v,local(r,s)[0],k
def loads(ctx,ty):
    for r,z,k,s in ctx.assigned('.*'):
        m=re.search(r'^(?:(?:copy |move )?\(\*(_\d+)\)|.*::(?:read|as_ref|copied)(?:::<[^()]+>)?\((?:copy |move )?(_\d+)\))',s)
        if not m:continue
        src=m[1]or m[2]
        dest=ptr(r,src);key,off,b=lookup(r,dest)
        if not key:continue
        t=local(z,k)[0]or''
        val=None
        if t==ty and any(a[1]=='read'and a[2:5]==[key,off,4]for a in z['access']):val=num(z,k)
        if t.endswith('Option<&'+ty+'>')and ptr(z,k)==dest:val=integer(b,4)
        if val is None:continue
        ctx.note(r,address=dest,key=key,read=val,output=t)
        yield r['n'],dest,val,key

def evaluate(ctx,p):
    w=[x for x in stores(ctx) if x[3] in ('*mut u32','&mut u32')]
    reads=list(loads(ctx,'u32'))
    if ctx.kind=='entry':return dict(executed=bool(w and reads))
    joined=[(x,y)for x in w for y in reads if x[1]==y[1]and x[4]==y[3]]
    return dict(identity=bool(joined),propagation=bool(joined)and all(x[2]==13 and y[2]==(42 if y[0]<x[0]else 13)for x,y in joined))
