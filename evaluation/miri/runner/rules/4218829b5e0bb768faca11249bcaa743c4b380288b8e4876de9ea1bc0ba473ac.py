from v2trace import *

def one(ctx,pattern):
    calls=ctx.frame(pattern)
    if len(calls)!=1:return None,None
    return calls[0],ctx.ret(calls[0])

def events(ctx,start,end,key,off,width=4):
    return [[r['n'],a[1],integer(r['memory'][key][-1][off*2:],width,True) if key in r['memory'] else None]
            for r in ctx.rows[start+1:end+1] for a in r['access']
            if a[1] in ('read','write') and a[2:5]==[key,off,width]]

def released(ctx,key):
    return [r['n'] for r in ctx.rows if any(e[1:3]==['deallocation',key] for e in r['access'])]

def nested(ctx,p):
    r,z=one(ctx,p['demo']);a,b=one(ctx,'unknown_code_1');c,d=one(ctx,'unknown_code_2')
    if not (z and b and d and r['n']<a['n']<=b['n']<c['n']<=d['n']<z['n']):return False
    pos=ptr(r,'_1');key,off,data=lookup(r,pos)
    if not key or not pos or lookup(a,ptr(a,'_1'))[:2]!=(key,off):return False
    inner=events(ctx,c['n'],d['n'],key,off)
    outer=events(ctx,d['n'],z['n'],key,off)
    writes=[n for n,k,v in outer if k=='write' and v==5]
    reads=[n for n,k,v in outer if k=='read' and v==5]
    ctx.note(r,object=[key,off,pos,integer(data,4)],helpers=[a['n'],c['n']],indirect=inner,direct=outer,returned=num(z,'_0'))
    return bool(integer(data,4)==0 and any(k=='write' for _,k,_ in inner)
                and writes and reads and writes[-1]<reads[-1] and num(z,'_0')==5)

def separate(ctx,p):
    r,z=one(ctx,p['call'])
    if not z:return False
    x,y=ptr(r,'_1'),ptr(r,'_2')
    k,o,a=lookup(r,x);l,t,b=lookup(r,y)
    if not (k and l and x and y and abs(x-y)>=4):return False
    first=events(ctx,r['n'],z['n'],k,o);second=events(ctx,r['n'],z['n'],l,t)
    value=integer(b,4,True);after=integer(lookup(z,y)[2],4,True)
    freed=released(ctx,k)
    ctx.note(r,args=[[k,o,integer(a,4,True)],[l,t,value]],first=first,second=second,returned=num(z,'_0'),after=after,freed=freed)
    if not (any(kind=='write' for _,kind,_ in first) and value is not None and after==value):return False
    if p['call']=='test':
        factories=[m['n'] for m,e,v,s in ctx.assigned(r'::from_raw\(')
                   if m['n']<r['n'] and lookup(e,ptr(e,v))[:2]==(k,o)]
        reads=[n for n,kind,_ in second if kind=='read']
        ctx.note(r,from_raw=factories,read=reads)
        return bool(factories and reads and value==42 and r['memory'][k][0]=='Machine(Rust)'
                    and len(freed)==1 and freed[0]>z['n'] and k in z['memory'])
    return bool(r['memory'][k][0]!='Machine(Rust)' or (len(freed)==1 and freed[0]>z['n']))

def newtype(ctx,p):
    r,z=one(ctx,p['call'])
    if not z:return False
    address=ptr(r,'_1');k,o,data=lookup(r,address)
    if not k or r['memory'][k][0]!='Machine(Rust)':return False
    h=octets(r,'_1') or ''
    second=integer(h[16:],4,True) if p['pair'] else None
    raw=[m['n'] for m,e,v,s in ctx.assigned(r'::into_raw\(') if e['n']<r['n'] and lookup(e,ptr(e,v))[:2]==(k,o)]
    callbacks=[m['n'] for m in ctx.calls if r['n']<m['n']<z['n'] and 'closure' in m['fn'] and ctx.ret(m)]
    freed=released(ctx,k)
    ctx.note(r,allocation=[k,o,address,integer(data,4,True)],raw=raw,second=second,callbacks=callbacks,return_step=z['n'],deallocation=freed)
    return bool(raw and integer(data,4,True)==0 and (not p['pair'] or second==0) and len(callbacks)==1
                and k in z['memory'] and len(freed)==1 and freed[0]>z['n'])

def evaluate(ctx,p):
    if ctx.kind!='entry':return client_result(ctx,p)
    return dict(operation=bool({'nested':nested,'separate':separate,'newtype':newtype}[p['check']](ctx,p)))


def client_result(ctx,p):
    calls=[r for r in ctx.frame(p['callee']) if ctx.ret(r)]
    samples=ctx.frame('__capture_client_words')
    values=[]
    if len(samples)==1:
        s=samples[0]
        values=[integer(octets(s,'_'+str(j+1)),8,True) for j in range(len(p['expected']))]
    ordered=bool(calls and samples and all(ctx.ret(r)['n']<samples[0]['n'] for r in calls))
    ctx.note(ctx.rows[-1],calls=[[r['n'],r['fn']] for r in calls],samples=len(samples),values=values,output=ctx.stdout.hex())
    return dict(outcome=bool(len(calls)>=p['count'] and len(samples)==1 and ordered and values==p['expected'] and ctx.stdout==b''))
