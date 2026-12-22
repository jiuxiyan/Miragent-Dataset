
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
        t=typ(z,k);js=keys(s)
        if not t.startswith('*const dyn ')or not js:continue
        if p['debug'] and 'Send' in t:continue
        j=js[0];u=typ(r,j);a=ptr(r,j);b=ptr(z,k)
        anymeta=integer(buf(z,k,8,8),8) not in (None,0)
        if p['debug']:ok='Debug' in t and at(z,k,4)==0 and ('Debug' in u or 'i32' in u)
        else:ok=any('Trait<'+ty+'>' in u and 'Trait<'+ty+'>' in t for ty in ['i32','u32']) and buf(z,k,16)==buf(r,j,16)
        events.append((r,a==b and a is not None and anymeta,ok,[u,t,a,b,at(z,k,4)]))
    return results(ctx,events)
