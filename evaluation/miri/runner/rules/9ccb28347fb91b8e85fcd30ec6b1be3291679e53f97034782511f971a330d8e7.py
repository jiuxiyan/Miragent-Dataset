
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
    events=[];reads=[];variants=[]
    for r,z,k,s in ctx.assigned('.'):
        js=keys(s)
        if not js:continue
        if 'Result<' in typ(r,js[0]) and typ(r,js[0]).startswith('*') and ('(*' in s or '::read' in s or '::as_ref' in s or 'discriminant' in s):reads.append([r['n'],ptr(r,js[0])])
        if 'discriminant(' in s:variants.append((r['n'],val(z,k)))
        if '::is_ok(' in s:variants.append((r['n'],1-val(z,k)))
        if '::is_err(' in s:variants.append((r['n'],val(z,k)))
    calls=[z for z in ctx.calls if z['fn'] in ('lol','wut')]
    if calls and reads and variants:
        r=calls[0];n,d=variants[-1]
        name='lol'if d==0 else 'wut'
        events.append((r,reads[0][0]<=n<r['n'] and d in (0,1) and len(calls)==1,r['fn']==name and ctx.stdout==(name+'\n').encode(),[reads,d,r['fn']]))
    return results(ctx,events)
