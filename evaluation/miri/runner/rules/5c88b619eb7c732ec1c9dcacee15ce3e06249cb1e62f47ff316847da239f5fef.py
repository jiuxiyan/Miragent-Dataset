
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
    events=[]
    for r in ctx.frame('foo'):
        z=ctx.ret(r)
        if not z:continue
        base=ptr(r,'_1');w=p['width']
        key,off,mem=lookup(r,base)
        if not key:continue
        result=ptr(z,'_0')
        vals=[]
        for a,b,k,s in ctx.assigned('.'):
            if not (a['fn']==('main'if w==4 else 'foo') and (a['n']<r['n']if w==4 else r['n']<=a['n']<z['n'])):continue
            if not re.search(r'::as_ref|::read|^(?:copy|move) \(\*',s) or not keys(s):continue
            if ptr(a,keys(s)[0])!=base:continue
            if '::as_ref' in s:
                if ptr(b,k)==base:vals.append(at(b,k,w))
            elif typ(b,k)==('i32' if w==4 else '(i32, i32)'):vals.append(integer(octets(b,k),w))
        if not vals:continue
        old=integer(mem,w);new=at(z,'_1',w)
        events.append((r,old is not None and vals[0]==old,old==new and (old==42 if w==4 else result==base+4),[key,off,old,vals,new,result,base]))
    return results(ctx,events)
