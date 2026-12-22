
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
    for r,z,k,s in ctx.assigned('.'):
        if 'closure' not in r['fn'] or typ(z,k) not in ('u32','i32') or '(*' not in s:continue
        for a in z['access']:
            if a[1]=='read' and a[4]==4 and a[2] in r['memory']:
                x=integer(r['memory'][a[2]][-1][a[3]*2:],4)
                events.append((r,x is not None and r['depth']>ctx.rows[0]['depth'],x==val(z,k)==p['v'],[a[2:5],x,val(z,k),s]))
    return results(ctx,events)
