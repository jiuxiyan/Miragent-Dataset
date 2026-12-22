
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
        args=[integer(octets(r,k),4,True)for k in ('_1','_2')[:p.get('args',1)]]
        if any(x is None for x in args) or typ(r,'_1')!='S':continue
        target=p.get('changed')
        if target:
            stores=[m['n']for m in ctx.rows[r['n']:z['n']]if m['step'].startswith('('+target+'.0:')and ' = ' in m['step']]
            ev.append((r,bool(stores),[args,stores,integer(octets(z,target),4,True)]))
        elif typ(z,'_0')=='S':
            result=integer(octets(z,'_0'),4,True)
            ev.append((r,result is not None,[args,result]))
    return ev

def evaluate(ctx,p):
    where=p.get('client')
    calls=[r for r in ctx.calls if re.search(p['call'],r['fn'])]
    if where:
        states=[[integer(octets(r,'_1'),4,True),integer(octets(ctx.ret(r),'_1'),4,True)]for r in calls if ctx.ret(r)]
        ctx.note(ctx.rows[-1],states=states,output=ctx.stdout.hex())
        return {where:states==[[-713,0],[2147483647,0]] and not ctx.stdout}
    actual=live(ctx,p,calls)
    for r,a,info in actual:ctx.note(r,match=bool(a),detail=json.loads(json.dumps(info)))
    return {'operation':bool(actual) and all(bool(a) for _,a,_ in actual)}
