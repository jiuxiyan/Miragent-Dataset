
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

def active(ctx,p):
    ev=[]
    for r,z,k,s in ctx.assigned('discriminant'):
        if 'closure' not in r['fn']:continue
        if not any('E' in typ(r,j) or 'closure' in typ(r,j) for j in keys(s)):continue
        v=val(z,k)
        ev.append((r,v in (0,1),[s,v]))
    return ev

def evaluate(ctx,p):
    ev=active(ctx,p) if not p.get('client') or p['client']=='execute' else []
    for r,b,detail in ev:ctx.note(r,valid=bool(b),detail=json.loads(json.dumps(detail)))
    if p.get('client')=='outcome':
        ds=[val(z,k) for r,z,k,s in ctx.assigned(r'::discriminant::<E>') if 'Discriminant<E>' in typ(z,k)]
        ctx.note(ctx.rows[-1],result=ctx.stdout.hex(),enum_tags=ds)
        return {'outcome':ds==[0,1] and ctx.stdout==p['expect'].encode()+b'\n'}
    if p.get('client')=='execute':
        visited=any(c['fn']=='__miragent_original_main' and ctx.ret(c) for c in ctx.calls)
        return {'execute':visited and bool(ev) and all(bool(b) for r,b,d in ev)}
    return {'operation':bool(ev)}
