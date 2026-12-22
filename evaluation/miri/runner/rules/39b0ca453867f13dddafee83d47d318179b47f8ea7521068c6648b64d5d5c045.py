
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
    for r,a,b,detail in events:ctx.note(r,operand=a,result=b,detail=json.loads(json.dumps(detail)))
    if ctx.kind=='entry':return dict(operation=bool(events))
    return dict(domain=bool(events) and all(bool(x[1]) for x in events),effect=bool(events) and all(bool(x[2])for x in events))

def evaluate(ctx,p):
    ev=[];ds=[]
    for r,z,k,s in ctx.assigned('discriminant'):
        if keys(s) and 'Foo' in typ(r,keys(s)[0]):ds.append([r['n'],integer(octets(z,k),4),at(r,keys(s)[0],4)])
    for r,z,k,s in ctx.assigned('Transmute'):
        if typ(z,k)!=p['ty']:continue
        ty,v=opval(r,s.split(' as ')[0]);out=integer(octets(z,k),4)
        ok=out==v and ty==p['source'] and v in p['values']
        if p['ty']=='Foo':ok=bool(ok and ds and ds[0][0]>r['n'] and ds[0][1:]==[v,v])
        ev.append((r,ty in ('i32','u32')and out is not None,ok,[ty,v,out,ds[:1]]))
    return results(ctx,ev)
