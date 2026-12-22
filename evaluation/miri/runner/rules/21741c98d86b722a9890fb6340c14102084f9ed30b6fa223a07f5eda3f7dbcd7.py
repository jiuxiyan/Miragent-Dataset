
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
    events=[];displays=[]
    for r,z,k,s in ctx.assigned('.'):
        ty=typ(z,k)
        if 'Display' in ty and ty.startswith('&dyn '):displays.append(ptr(z,k))
        if not ty.startswith('*const dyn ') or 'Debug' not in ty or 'Send' in ty or not keys(s):continue
        j=keys(s)[0];source=typ(r,j)
        if 'Debug' not in source or 'Send' not in source or 'Sync' not in source:continue
        a,b=buf(r,j,16),buf(z,k,16)
        events.append((r,len(a)==32 and ptr(r,j) is not None,a[:16]==b[:16] and integer(a[16:],8) not in (None,0) and integer(b[16:],8) not in (None,0) and all(v==ptr(r,j) for v in displays),[source,ty,a,b,displays]))
    return results(ctx,events)
