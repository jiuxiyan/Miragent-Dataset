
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
    events=[]
    for r in ctx.rows:
        z=ctx.after(r);s=r['step'];ks=keys(s)
        if not z or 'switchInt(' not in s or not ks:continue
        j=ks[0];ty=typ(r,j)
        if not ty.startswith('&') or '(*' not in s:continue
        cells=lookup(r,ptr(r,j));x=integer(cells[2],4)
        events.append((r,ty=='&i32' and x is not None,'0:' in s and any(a[1:5]==['read',cells[0],cells[1],4]for a in z['access']),[ty,cells[:2],x,s]))
    return results(ctx,events)
