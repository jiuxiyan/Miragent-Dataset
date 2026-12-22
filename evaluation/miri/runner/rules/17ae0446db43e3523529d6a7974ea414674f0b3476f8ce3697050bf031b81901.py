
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

def inspect_call(ctx,r,p):
    z=ctx.ret(r);ty=typ(r,'_1');w=p['width']
    a=ptr(r,'_1');x=at(r,'_1',w)
    if not z or a is None or x is None:return None
    reads=[];values=[];tests=[]
    for m in ctx.rows[r['n']:z['n']]:
        if m['fn']!=r['fn']:continue
        q=ctx.after(m);s=m['step'];js=keys(s)
        if not q:continue
        if any(b[1]=='read' and b[5]==a and b[4]==w for b in q['access']):reads.append(m['n'])
        if js and ' = ' in s and typ(q,js[0])=='u32':values.append(val(q,js[0]))
        if 'switchInt(' in s or 'PlaceMention' in s:tests.append(s)
    y=integer(lookup(z,a)[2],w)
    valid=x in (0,1,2) if w==1 else x<=0x10ffff and not 0xd800<=x<=0xdfff
    if p['what']=='enum':okay=bool(values) and values[-1]==x
    elif p['what']=='char':okay=val(z,'_0')==x
    else:okay=bool(tests)
    return (r,valid and bool(reads) and x==y and okay,[a,ty,x,y,reads,values,tests,local(z,'_0')])
def evaluate(ctx,p):
    calls=[r for r in ctx.calls if r['fn']==p['call']]
    out=[inspect_call(ctx,r,p)for r in calls]
    for item in out:
        if item:ctx.note(item[0],valid=item[1],detail=json.loads(json.dumps(item[2])))
    if ctx.kind=='entry':return {'operation':bool(out) and all(v and v[2][4] for v in out)}
    expect=p['xs']
    ok=len(out)==len(expect) and all(v and v[1] and v[2][2]==x for v,x in zip(out,expect))
    return {'outcome':bool(ok and captured(ctx,p))}

def captured(ctx,p):
    samples=[r for r in ctx.calls if r['fn'].endswith('__capture_client_words')]
    if len(samples)!=1:return False
    r=samples[0]
    observations=[integer(octets(r,'_'+str(n+1)),8,True) for n in range(len(p['words']))]
    ctx.note(r,measured=observations,output=ctx.stdout.hex())
    return observations==p['words'] and ctx.stdout==b''
