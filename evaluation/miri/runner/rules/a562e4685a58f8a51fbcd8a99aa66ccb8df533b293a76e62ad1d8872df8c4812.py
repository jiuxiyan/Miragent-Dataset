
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
    seen={'Foo':[],'Bar':[]}
    for r,z,k,s in ctx.assigned('.'):
        t=typ(z,k)
        if t=='[u8; 8]' and keys(s) and typ(r,keys(s)[0])=='&Bar' and '(*' in s:
            snapshot=buf(z,k,8)
            if snapshot==lookup(r,ptr(r,keys(s)[0]))[2]:seen['Bar'].append(snapshot);ctx.note(r,bar_bytes=snapshot)
        if t not in seen or not re.search(r'::read|copy \(|move \(',s):continue
        b=buf(z,k,8);seen[t].append(b)
        ctx.note(r,result=t,snapshot=b)
    if min(map(len,seen.values()))<2:return results(ctx,[])
    good=True;defined=True
    for j,(f,b) in enumerate(zip(seen['Foo'],seen['Bar'])):
        defined=defined and integer(b,8)is not None
        good=good and f[:4]==b[:4] and f[8:16]==b[8:16] and (b=='00'*8 if not j else integer(b,2)==1 and integer(b[8:],4)==2)
    return results(ctx,[(ctx.rows[-1],defined,good,seen)])
