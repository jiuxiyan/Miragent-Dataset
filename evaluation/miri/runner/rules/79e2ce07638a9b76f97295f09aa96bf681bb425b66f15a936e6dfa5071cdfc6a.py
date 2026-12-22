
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
    for r in calls:
        z=ctx.ret(r)
        if not z:continue
        a=ptr(r,'_1');key,off,b=lookup(r,a)
        if not key:continue
        writes=[]
        for m in ctx.rows:
            if m['fn']!='main' or not re.search(r'^\(\*|::write',m['step']):continue
            t=ctx.after(m)
            if not t:continue
            for v in t['access']:
                if v[1:5]==['write',key,off,4]:writes.append([m['n'],integer(t['memory'][key][-1][off*2:],4)])
        if not writes:continue
        other=integer(buf(r,'_1',8,8),8) if p['pair'] else None
        ev.append((r,integer(b,4)==42 and (not p['pair'] or other==a+4 and integer(b[8:],4)==31) and (p['optional'] or writes[-1][0]<r['n']),[typ(r,'_1'),key,off,b,writes,other]))
    return ev

def evaluate(ctx,p):
    where=p.get('client')
    calls=[r for r in ctx.calls if re.search(p['call'],r['fn'])]
    if where:
        line=ctx.stdout.splitlines()
        valid=len(calls)>=p['count'] and bool(line)
        ctx.note(ctx.rows[-1],calls=[[r['n'],r['fn']]for r in calls],observed=[v.hex()for v in line])
        return {where:valid and len(line)==1 and line[-1]==p['expect'].encode()}
    actual=live(ctx,p,calls)
    for r,a,info in actual:ctx.note(r,match=bool(a),detail=json.loads(json.dumps(info)))
    return {'operation':bool(actual) and all(bool(a) for _,a,_ in actual)}
