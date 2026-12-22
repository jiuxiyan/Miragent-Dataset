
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
    for r,a,b,detail in events:ctx.note(r,operand=a,result=b,detail=detail)
    if ctx.kind=='entry':return dict(operation=bool(events))
    return dict(domain=bool(events) and all(bool(x[1]) for x in events),effect=bool(events) and all(bool(x[2])for x in events))

def evaluate(ctx,p):
    hits=[]
    for r,z,k,s in ctx.assigned('.'):
        if not re.search(r'::(?:read|as_ref)\b|^(?:copy|move) \(\(*\*',s) or not keys(s):continue
        j=keys(s)[0]
        if not typ(r,j).startswith('*const '):continue
        ref='::as_ref' in s;expected=p['v']
        if not (typ(z,k)=='i32' or ref and 'Option<&i32>' in typ(z,k)):continue
        x=at(r,j,4)
        y=at(z,k,4) if ref else val(z,k)
        hits.append((r,x is not None and (not ref or ptr(r,j)==ptr(z,k)) and not ctx.frame('f'),x==y==expected,[ptr(r,j),x,y]))
    return results(ctx,hits)
