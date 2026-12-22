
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
        a=ptr(r,'_1');mem=lookup(r,a)[2]
        if p['slice']:a=integer(mem,8)
        if a is None:continue
        writes=[];reads=[]
        for m in ctx.rows:
            end=ctx.after(m)
            if m['fn']!='main' or not end:continue
            s=m['step'];ks=keys(s)
            if not ks:continue
            if re.search(r'^\(\*|::write',s):
                for u in end['access']:
                    if u[1]=='write' and u[5]==a and u[4]==4:writes.append([m['n'],integer(lookup(end,a)[2],4)])
            if re.search(r'= (?:copy|move) \(\*|::read|::as_ref',s) and any(ptr(m,v)==a for v in ks[1:]):reads.append(m['n'])
        if p['write']:
            ok=any(first<last and x==1 and y==2 and (z['n']<first or first<r['n'] and z['n']<last) for first,x in writes for last,y in writes)
        else:ok=bool(reads)
        ev.append((r,ok,[a,mem,writes,reads,local(z,'_0')]))
    return ev

def evaluate(ctx,p):
    where=p.get('client')
    calls=[r for r in ctx.calls if re.search(p['call'],r['fn'])]
    if where and p.get('words'):return {where:len(calls)>=p['count'] and captured(ctx,p)}
    if where:
        line=ctx.stdout.splitlines()
        valid=len(calls)>=p['count'] and bool(line)
        ctx.note(ctx.rows[-1],calls=[[r['n'],r['fn']]for r in calls],observed=[v.hex()for v in line])
        return {where:valid and line[-1]==p['expect'].encode()}
    actual=live(ctx,p,calls)
    for r,a,info in actual:ctx.note(r,match=bool(a),detail=json.loads(json.dumps(info)))
    return {'operation':bool(actual) and all(bool(a) for _,a,_ in actual)}

def captured(ctx,p):
    samples=[r for r in ctx.calls if r['fn'].endswith('__capture_client_words')]
    if len(samples)!=1:return False
    r=samples[0]
    observations=[integer(octets(r,'_'+str(n+1)),8,True) for n in range(len(p['words']))]
    ctx.note(r,measured=observations,output=ctx.stdout.hex())
    return observations==p['words'] and ctx.stdout==b''
