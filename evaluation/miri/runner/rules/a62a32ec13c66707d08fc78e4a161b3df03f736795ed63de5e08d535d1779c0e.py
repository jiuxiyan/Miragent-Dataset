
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
    for r in ctx.frame('evil'):
        a=ptr(r,'_1');z=ctx.ret(r)
        if not z:continue
        key,off,b=lookup(r,a)
        for m in ctx.rows:
            if not r['n']<=m['n']<z['n'] or not re.search(r'^\(\*|::write',m['step']):continue
            end=ctx.after(m)
            for w in end['access']:
                if w[1]=='write' and w[2:4]==[key,off]:
                    events.append((m,typ(r,'_1')=='&mut Bool',w[4]==4 and at(z,'_1',4)==0 and ctx.stdout==b'True\n',[key,off,w[4],b]))
    return results(ctx,events)
