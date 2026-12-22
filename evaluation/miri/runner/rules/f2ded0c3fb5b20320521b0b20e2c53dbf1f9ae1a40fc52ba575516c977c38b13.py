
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
    live={};writes={};events=[]
    for r in ctx.rows:
        z=ctx.after(r);s=r['step'];ks=keys(s)
        if not z or not ks:continue
        k=ks[0]
        if s.startswith('StorageLive'):live.setdefault(k,[]).append(r['n'])
        if not s.startswith(k+' = ') or typ(z,k)!='i32':continue
        v=val(z,k)
        if p['twice']:
            if len(ks)>1 and len(live.get(ks[1],[]))>=2:
                j=ks[1];epochs=live[j];data=writes.get(j,[])
                if data:events.append((r,any(epochs[0]<n<epochs[-1] for n,_ in data)and data[-1][0]>epochs[-1],v==val(r,j)==42 and all(x==42 for n,x in data),[epochs,data,v]))
        else:
            events.append((r,not live.get(k) or live[k][-1]<r['n'],v==42,[k,v]))
        writes.setdefault(k,[]).append((r['n'],v))
    return results(ctx,events)
