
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
    for r,z,k,s in ctx.assigned(r'::drop_in_place|::drop\b'):
        if 'PartialDrop' not in s or not keys(s):continue
        j=keys(s)[0];a=ptr(r,j);byval=typ(r,j)=='PartialDrop'
        drops=[d for d in ctx.calls if r['n']<d['n']<z['n'] and 'drop' in d['fn']and typ(d,'_1')=='&mut HasDrop']
        if not drops:continue
        d=drops[0];b=ptr(d,'_1');x=lookup(d,b)[2]
        events.append((r,len(drops)==1 and integer(x,2)is not None,b is not None and b%2==0 and (a==b if not byval else buf(r,j,2)==x[:4]),[s,a,b,x]))
    return results(ctx,events)
