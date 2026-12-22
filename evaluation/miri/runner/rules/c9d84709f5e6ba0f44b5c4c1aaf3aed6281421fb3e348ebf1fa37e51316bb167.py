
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
    casts=[];events=[];boxes=[]
    for r,z,k,s in ctx.assigned('.'):
        if typ(z,k)!='bool':continue
        if 'Transmute' in s:
            t,x=opval(r,s.split(' as ')[0]);casts.append([t,x,val(z,k),k])
        elif 'black_box' in s:boxes.append(val(z,k))
        elif casts and re.search(r'^(Eq|Ne)\(|::(?:eq|ne)\(',s):
            a=[val(r,j)if typ(r,j)=='bool' else integer(lookup(z,ptr(r,j))[2],1) for j in keys(s) if typ(r,j) in ('bool','&bool')]
            if len(a)!=2:continue
            neg=bool(re.search(r'^Ne|::ne\(',s))
            t,x,y,_=casts[-1]
            events.append((r,x==y and x in (0,1),bool(t=='u8' and a[0]==y and boxes and a[1]==boxes[-1] and val(z,k)==int((a[0]==a[1])!=neg)),[casts,boxes,a,val(z,k)]))
    return results(ctx,events)
