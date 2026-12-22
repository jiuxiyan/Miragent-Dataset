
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
    ev=[]
    for r in ctx.frame('foo'):
        z=ctx.ret(r);root=ptr(r,'_1')
        if not z:continue
        key,off,b=lookup(r,root);old=integer(b,8)
        writes=[];reads=[];raw=[]
        for m in ctx.rows:
            if not r['n']<=m['n']<z['n'] or m['fn']!='foo':continue
            end=ctx.after(m);s=m['step'];ks=keys(s)
            if not ks or not end:continue
            if typ(end,ks[0]).startswith('*') and ptr(end,ks[0]) in (root,root+4):raw.append(m['n'])
            if re.search(r'^\(\*|::write',s):
                if any(a[1]=='write' and a[2]==key for a in end['access']):
                    writes.append([m['n'],integer(end['memory'][key][-1][off*2:],8)])
            if re.search(r'::read|::as_ref|= (?:copy|move) \(\*',s):
                if any(a[1]=='read'and a[2]==key for a in end['access'])or '::as_ref'in s:reads.append(m['n'])
        if not raw or (p['write'] and (not writes or not reads)):continue
        final=at(z,'_1',8);ret=ptr(z,'_0')
        correct=final==old and ret==root+4
        if p['write']:correct=correct and reads[0]<writes[0][0] and writes[-1][1]==old and (not p['temp'] or any(v==42+(23<<32)for _,v in writes))
        ev.append((r,old is not None and typ(r,'_1')=='&mut (i32, i32)',correct,[root,old,reads,writes,ret,final]))
    return results(ctx,ev)
