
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
    for r,z,k,s in ctx.assigned(r'&raw const .*\.1:'):
        if not keys(s) or typ(r,keys(s)[0])!='MyUninit':continue
        a=ptr(z,k);x=integer(octets(r,keys(s)[0]),p['width'])
        if a is None or x is None:continue
        for m,q,j,expr in ctx.assigned('::read'):
            if m['n']<=r['n'] or not keys(expr) or ptr(m,keys(expr)[0])!=a:continue
            if typ(q,j)!='['+p['ty']+'; 1]'or not any(b[1]=='read' and b[5]==a and b[4]==p['width']for b in q['access']):continue
            v=integer(octets(q,j),p['width'])
            valid=v in (0,1) if p['ty']=='bool' else v is not None and v<=0x10ffff and not 0xd800<=v<=0xdfff
            ev.append((m,valid and x==v,[p['ty'],a,x,v,r['n']]))
    for r,z,k,s in ctx.assigned(r'\.1:'):
        if typ(z,k)!='['+p['ty']+'; 1]' or not keys(s):continue
        j=keys(s)[0]
        if typ(r,j)!='MyUninit':continue
        before=integer(octets(r,j),p['width']);v=integer(octets(z,k),p['width'])
        valid=v in (0,1) if p['ty']=='bool' else v is not None and v<=0x10ffff and not 0xd800<=v<=0xdfff
        ev.append((r,valid and before==v,[p['ty'],before,v]))
    return ev

def evaluate(ctx,p):
    ev=active(ctx,p) if not p.get('client') or p['client']=='execute' else []
    for r,b,detail in ev:ctx.note(r,valid=bool(b),detail=json.loads(json.dumps(detail)))
    if p.get('client')=='outcome':
        ctx.note(ctx.rows[-1],result=ctx.stdout.hex())
        return {'outcome':captured(ctx,p)}
    if p.get('client')=='execute':
        visited=any(c['fn']=='__miragent_original_main' and ctx.ret(c) for c in ctx.calls)
        return {'execute':visited and bool(ev) and all(bool(b) for r,b,d in ev)}
    return {'operation':bool(ev)}

def captured(ctx,p):
    samples=[r for r in ctx.calls if r['fn'].endswith('__capture_client_words')]
    if len(samples)!=1:return False
    r=samples[0]
    observations=[integer(octets(r,'_'+str(n+1)),8,True) for n in range(len(p['words']))]
    ctx.note(r,measured=observations,output=ctx.stdout.hex())
    return observations==p['words'] and ctx.stdout==b''
