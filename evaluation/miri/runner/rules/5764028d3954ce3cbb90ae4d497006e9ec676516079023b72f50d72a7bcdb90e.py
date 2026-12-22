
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
    for r,z,k,s in ctx.assigned(r'::foo\('):
        if not keys(s):continue
        j=keys(s)[0];t=typ(r,j)
        if 'dyn ' not in t:continue
        a=ptr(r,j)
        if p.get('higher'):
            casts=[[m['n'],typ(end,d),ptr(end,d)]for m,end,d,expr in ctx.assigned(r'Transmute|PtrToPtr') if m['n']<r['n'] and 'Trait' in typ(end,d)]
            ok='fn(' in t and any(addr==a for _,_,addr in casts) and typ(z,k)=='()'
            ev.append((r,ok,[t,a,casts]))
        else:
            src=integer(lookup(r,a)[2],1);res=val(z,k);u=typ(z,k)
            ev.append((r,src is not None and res is not None and u in ('u8','bool') and u in t,[t,src,u,res]))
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
