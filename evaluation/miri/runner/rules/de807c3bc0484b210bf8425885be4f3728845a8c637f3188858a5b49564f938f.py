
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
    sources=[];events=[]
    for r,z,k,s in ctx.assigned('.'):
        js=keys(s);ty=typ(z,k)
        if not js:continue
        if re.search(r'::assume_init|::read|::as_ref|^(?:copy|move) \(\*',s):
            if '::as_ref' in s:x=at(z,k,4)
            elif ty in ('i32','[i32; 1]'):x=integer(octets(z,k),4)
            else:continue
            sources.append(x)
        if sources and re.search(r'^Add(?:WithOverflow)?\(|::(?:checked_|overflowing_|saturating_|wrapping_)?add\(',s):
            args=s.split('(',1)[1].split(')',1)[0].split(',')
            if len(args)!=2:continue
            a,b=[opval(r,j.strip())[1]for j in args]
            if None in (a,b):continue
            result=integer(buf(z,k,4,4 if 'Option' in ty else 0),4,True)
            events.append((r,sources[0] is not None and typ(r,js[0])=='i32',a%2**32==sources[0] and result==a+b,[sources,a,b,result]))
    return results(ctx,events)
