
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
    ev=[];seen=set()
    for r,z,k,s in ctx.assigned(r'discriminant|\.0: u8'):
        js=keys(s)
        if not js:continue
        j=js[0];t=typ(r,j)
        for name in ('Exhaustive','NonExhaustive'):
            if t.split(' ')[-1].strip('&')!=name or name in seen:continue
            seen.add(name)
            b=lookup(z,ptr(r,j))[2] if t.startswith(('*','&'))else octets(r,j)
            tag=integer(b,1)
            if 'discriminant' in s:tag=val(z,k)
            ev.append((r,integer(b,2)is not None,tag==p['tag'],[t,b,tag,s]))
    for r in ctx.find(r'^PlaceMention'):
        j=keys(r['step'])[0];ty=typ(r,j)
        if ty not in ('&Exhaustive','Exhaustive') or 'Exhaustive' in seen:continue
        b=lookup(r,ptr(r,j))[2] if ty.startswith('&') else octets(r,j)
        seen.add('Exhaustive')
        ev.append((r,integer(b,2)is not None,integer(b,1)==p['tag'],[ty,b,'wildcard place']))
    return results(ctx,ev if len(seen)==2 else [])
