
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
    for r,z,k,s in ctx.assigned(r'::(?:assume_init|zeroed|write)\b'):
        ty=typ(z,k);js=keys(s)
        if '[' not in ty or 'MaybeUninit' in ty:continue
        w=p['width'];out=buf(z,k,w)
        if '::write(' in s:
            if not js:continue
            out=(lookup(z,ptr(z,k))[2]or'')[:w*2]
            source=buf(r,js[-1],w)
            ty=ty.removeprefix('&mut ')
        elif '::zeroed' in s:source='00'*w
        elif js:source=buf(r,js[0],w)
        else:continue
        events.append((r,integer(out,w)is not None,ty==p['ty'] and out==source,[ty,source,out]))
    return results(ctx,events)
