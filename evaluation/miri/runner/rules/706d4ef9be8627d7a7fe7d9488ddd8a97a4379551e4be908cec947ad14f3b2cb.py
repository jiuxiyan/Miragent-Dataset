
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

def live(ctx,p,calls):
    ev=[]
    for r,z,k,s in ctx.assigned(r'Transmute|::read|^(copy|move) \(\*'):
        if typ(z,k)!='Foo':continue
        x=integer(octets(z,k),1)
        ev.append((r,x in (0,1,2,4),[s,x]))
    for r,z,k,s in ctx.assigned(r'^&\(\*'):
        if typ(z,k)!='&Foo' or typ(r,keys(s)[0])!='*const Foo':continue
        a=ptr(z,k);x=at(z,k,1)
        actual=[m['n']for m in ctx.rows[r['n']+1:] if 'discriminant' in m['step'] and keys(m['step']) and ptr(m,keys(m['step'])[-1])==a and 'Foo' in typ(m,keys(m['step'])[-1])]
        ev.append((r,bool(actual)and x in (0,1,2,4),[s,x,actual]))
    return ev if {e[2][1]for e in ev}=={0,1,2,4} else []

def evaluate(ctx,p):
    where=p.get('client')
    calls=[r for r in ctx.calls if re.search(p['call'],r['fn'])]
    if where:
        line=ctx.stdout.splitlines()
        valid=len(calls)>=p['count'] and bool(line)
        ctx.note(ctx.rows[-1],calls=[[r['n'],r['fn']]for r in calls],observed=[v.hex()for v in line])
        return {where:valid and line[-1]==p['expect'].encode()}
    actual=live(ctx,p,calls)
    for r,a,info in actual:ctx.note(r,match=bool(a),detail=json.loads(json.dumps(info)))
    return {'operation':bool(actual) and all(bool(a) for _,a,_ in actual)}
