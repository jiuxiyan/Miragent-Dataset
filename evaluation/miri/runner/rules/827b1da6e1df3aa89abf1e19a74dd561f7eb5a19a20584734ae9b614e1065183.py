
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
    ev=[]
    for r in ctx.frame('foo'):
        z=ctx.ret(r);a=ptr(r,'_1')
        if not z:continue
        for h in ctx.frame('unknown_code'):
            if r['n']<h['n']<z['n']:
                ev.append((r,ptr(h,'_1')==a,at(h,'_1',4)==at(z,'_1',4)==val(z,'_0')==5 and ctx.stdout==b'5\n',[a,at(h,'_1',4),val(z,'_0')]))
    return results(ctx,ev)
