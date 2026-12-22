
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
    out=[]
    for r in calls:
        z=ctx.ret(r);j=p.get('slot','_1')
        if not z:continue
        loc=ptr(r,j);key,off,data=lookup(r,loc)
        if not key:continue
        end=lookup(z,loc)[2];ops=[]
        for m in ctx.rows:
            if not r['n']<=m['n']<z['n'] or m['fn']!=r['fn']:continue
            a=ctx.after(m);s=m['step']
            if not a:continue
            if '::as_ref' in s and keys(s) and ptr(a,keys(s)[0])==loc:ops.append(['read',off,0])
            if re.search(r'::read|::write|^\(\*|^_\d+ = (copy|move) \(\*|\.0:|\.1:|::replace',s):
                for b in a['access']:
                    if b[2]==key and b[1] in ('read','write'):ops.append([b[1],b[3],b[4]])
        needed=p.get('access')
        if needed and not any(v[0]==needed for v in ops):continue
        if p.get('byvalue') and (typ(r,'_1')!='S' or integer(octets(r,'_1'),4)is None):continue
        out.append((r,True,[typ(r,j),key,off,data,end,ops,local(z,'_0')]))
    return out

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
