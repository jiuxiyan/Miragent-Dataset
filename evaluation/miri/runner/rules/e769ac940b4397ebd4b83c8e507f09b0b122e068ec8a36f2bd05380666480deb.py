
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
    writes=[w for w in stores(ctx)if w[3]in('*mut i32','&mut i32')]
    refs=[];boxed=set()
    for r in ctx.rows:
        for loc,(ty,b)in r['values'].items():
            if ty and ty.endswith('Box<&i32>'):
                key,off,raw=lookup(r,ptr(r,loc))
                if key and off==0:boxed.add(key)
    for r,z,k,s in ctx.assigned('.*'):
        if local(z,k)[0]!='&i32':continue
        addr=ptr(z,k);owner,off,b=lookup(z,addr)
        if not owner:continue
        stored=any(e[1]=='read'and e[2]in boxed and e[4]==8 and e[2]in r['memory']and integer(r['memory'][e[2]][-1],8)==addr for e in z['access'])
        if stored:
            refs.append((r['n'],addr,integer(b,4),owner))
            ctx.note(r,borrow=addr,allocation=owner,content=integer(b,4))
    reads=refs if boxed else list(loads(ctx,'i32'))
    if ctx.kind=='entry':return dict(store_and_load=bool(writes and reads))
    same=bool(reads and writes)and all(any(a==b and owner==src for _,a,v,t,owner in writes)for _,b,y,src in reads)
    return dict(shared_object=same,contents=bool(reads and writes)and all(y==42 for _,b,y,src in reads)and all(v==42 for _,a,v,t,owner in writes))
