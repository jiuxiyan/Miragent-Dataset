
from v2trace import *
def typ(r,k):return local(r,k)[0]or''
def keys(s):return re.findall(r'_\d+',s)
def buf(r,k,w,off=0):return (octets(r,k)or'')[off*2:(off+w)*2]
def at(r,k,w):
    return integer(lookup(r,ptr(r,k))[2],w)
def val(r,k):
    t=typ(r,k);b=octets(r,k)
    if t=='bool':return integer(b,1)
    if t=='char':return integer(b,4)
    if re.fullmatch('[iu][0-9]+',t):return integer(b,int(t[1:])//8,t[0]=='i')
    return num(r,k)
def results(ctx,events):
    for r,a,b,detail in events:ctx.note(r,operand=a,result=b,detail=detail)
    if ctx.kind=='entry':return dict(operation=bool(events))
    return dict(domain=bool(events) and all(bool(x[1]) for x in events),effect=bool(events) and all(bool(x[2])for x in events))

def evaluate(ctx,p):
    fields={};events=[]
    for r in ctx.rows:
        z=ctx.after(r);s=r['step'];ks=keys(s)
        if not z or not ks:continue
        k=ks[0]
        if typ(z,k)!='([u8; 1],)':continue
        if s.startswith('('+k+'.0:'):fields[k]=(r['n'],buf(z,k,1))
        if s.startswith(k+' = ') and k in fields:
            a,x=fields[k];y=buf(z,k,1)
            events.append((r,a<r['n'] and len(x)==2,x==y=='00',[k,x,y]))
    return results(ctx,events)
