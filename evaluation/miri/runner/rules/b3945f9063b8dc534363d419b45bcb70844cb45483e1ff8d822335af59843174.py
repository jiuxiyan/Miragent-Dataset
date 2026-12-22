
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
    ev=[];w=p['width']
    for r,z,k,s in ctx.assigned(r'::read|::as_ref|^(?:copy|move) \(\*'):
        if not keys(s):continue
        j=keys(s)[0];src=typ(r,j);dst=typ(z,k)
        if not src.startswith('*'):continue
        key,off,b=lookup(r,ptr(r,j))
        if not key or r['memory'][key][1]!=4:continue
        w=1 if src.endswith(' u8') else p['width']
        data=integer(b,w)
        if '::as_ref' in s:result=at(z,k,w)
        else:result=integer(octets(z,k),w)
        ev.append((r,data is not None and data==result,off==p['off'] and src.endswith(p['ty']) and p['ty'] in dst,[key,off,src,dst,result]))
    return results(ctx,ev)
