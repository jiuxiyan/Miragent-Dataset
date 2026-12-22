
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

def live(ctx,p,calls):
    out=[]
    for r in calls:
        if r['fn']!='docall':continue
        cs=[z for z in calls if z['fn']=='callee' and z['n']>r['n']]
        if not cs:continue
        key,off,old=lookup(r,ptr(r,'_1'))
        if old and len(old)>=264:
            last=next((m['memory'][key][-1]for m in reversed(ctx.rows) if key in m['memory']),None)
            debug=re.findall(rb'\.0 = (-?\d+)',ctx.stderr)
            out.append((r,bool(b'panicked' in ctx.stderr) and all(int(v)==integer(old,4,True)for v in debug),[key,old,last,cs[0]['n'],ctx.stderr.decode(errors='replace')[-160:]]))
    return out

def evaluate(ctx,p):
    where=p.get('client')
    calls=[r for r in ctx.calls if re.search(p['call'],r['fn'])]
    if where:
        line=ctx.stdout.splitlines()
        valid=len(calls)>=p['count'] and bool(line)
        ctx.note(ctx.rows[-1],calls=[[r['n'],r['fn']]for r in calls],observed=[v.hex()for v in line])
        return {where:valid and line[-1]==p['expect'].encode()}
    actual=live(ctx,p,calls)
    for r,a,info in actual:ctx.note(r,match=bool(a),detail=json.loads(json.dumps(info)))
    return {'operation':bool(actual) and all(bool(a) for _,a,_ in actual)}
