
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
    polls=[];refs=[];writes=[]
    for r,z,k,s in ctx.assigned('.'):
        if r['fn']!='main':continue
        if '::poll(' in s and 'Poll<()>' in typ(z,k):
            js=keys(s); polls.append((r,ptr(r,js[0]),integer(octets(z,k),1),ptr(r,js[-1])))
        if re.search(r'::(?:as_ref|into_ref)\b',s) and 'Pin<&' in typ(z,k):refs.append((r['n'],ptr(z,k)))
    for r in ctx.rows:
        z=ctx.after(r)
        if not z or not re.search(r'::(?:store|set|replace|write)\b|^\(\*_\d+\) = ',r['step']):continue
        for a in z['access']:
            if a[1]=='write' and a[4]==1 and a[2] in z['memory'] and a[2] in r['memory']:
                key,off=a[2:4]
                if not polls or key!=lookup(r,polls[-1][1])[0]:continue
                v=lambda e:integer(e['memory'][key][-1][2*off:],1)
                writes.append([r['n'],key,off,v(r),v(z)])
    if len(polls)!=2 or not refs or len(writes)!=2:return results(ctx,[])
    a,b=polls;first,last=writes
    same=bool(a[1] and a[1]==b[1] and a[3]==b[3] and first[1:3]==last[1:3] and any(a[0]['n']<first[0]<n<b[0]['n']<last[0] and x==a[1] for n,x in refs))
    return results(ctx,[(a[0],same,a[2]==b[2]==1 and first[3:]==[0,1] and last[3:]==[1,1],[a[1:],b[1:],refs,writes])])
