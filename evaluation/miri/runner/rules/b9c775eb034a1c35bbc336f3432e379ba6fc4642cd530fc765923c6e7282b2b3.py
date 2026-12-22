from v2trace import *

def call(ctx,name):
    matches=ctx.frame(name)
    if len(matches)!=1:return None,None
    return matches[0],ctx.ret(matches[0])

def references(ctx,fn,addr0):
    vals=[]
    for r,z,k,s in ctx.assigned(r'^&(?:mut )?\(\*_|::as_(?:ref|mut)\('):
        if r['fn']!=fn:continue
        ty=local(z,k)[0] or ''
        if (ty.startswith('&') or 'Option<&' in ty) and ptr(z,k)==addr0:
            vals.append([r['n'],s,ty,addr0])
    return vals

def workers_access(ctx):
    w,born,waits,done=threads(ctx)
    r,z=call(ctx,'thread_1');v,f=call(ctx,'thread_2')
    if not (z and f and done and len(w)==2 and {r['thread'],v['thread']}==set(w)):return False
    u=ptr(r,'_1');k,o,b=lookup(r,u)
    if not k or lookup(v,ptr(v,'_1'))[:2]!=(k,o) or r['memory'][k][0]!='Stack':return False
    borrowed=references(ctx,'thread_1',u)
    stores=[m['n'] for m in ctx.rows[v['n']+1:f['n']+1] if any(a[:5]==[v['thread'],'write',k,o,1] for a in m['access'])]
    before,after=sorted(((r,z),(v,f)),key=lambda a:a[0]['n'])
    x,y=[dict(n=a['n'],end=e['n'],thread=a['thread']) for a,e in (before,after)]
    ordered=joined(born,waits,x['thread'],y['thread'],y['n']) or handshake(ctx,sync_ops(ctx),x,y)
    ctx.note(r,storage=[k,o,u],borrowed=borrowed,stores=stores,ordered=ordered)
    return bool(borrowed and stores and ordered)

def project(ctx):
    r,z=call(ctx,'direct_raw');v,f=call(ctx,'via_ref')
    if not (z and f and z['n']<v['n']):return False
    args=[ptr(x,'_1') for x in (r,v)]
    returns=[ptr(e,'_0') for e in (z,f)]
    raw=[m['n'] for m,e,k,s in ctx.assigned('without_provenance') if m['n']<r['n'] and ptr(e,k)==16]
    ctx.note(r,created=raw,inputs=args,results=returns)
    return bool(raw and args==[16,16] and all(local(e,'_0')[0]=='*const i32' for e in (z,f)) and None not in returns)

def storage(ctx):
    r,z=call(ctx,'make_ref')
    if not z:return False
    u=ptr(r,'_1');k,o,b=lookup(r,u)
    if not k or ptr(z,'_0')!=u or lookup(z,u)[:2]!=(k,o):return False
    uses=[]
    for m in ctx.rows[z['n']+1:]:
        e=ctx.after(m)
        if not e or m['fn']!='main':continue
        if not re.search(r'^\(\*_|= (?:copy |move )?\(\*_|::read|::write|::copied',m['step']):continue
        for x in e['access']:
            if x[1] in ('read','write') and x[2:5]==[k,o,4]:
                raw=e['memory'].get(k)
                uses.append([m['n'],x[1],integer(raw[-1][o*2:],4,True) if raw else None])
    ctx.note(r,storage=[k,o,u],returned=ptr(z,'_0'),accesses=uses,output=ctx.stdout.hex())
    if not uses:return False
    first=uses[0]
    return bool(first[2] is not None and (first[1]=='write' or ctx.stdout==str(first[2]).encode()+b'\n'))

def registered(ctx):
    r,z=call(ctx,'fill');v,f=call(ctx,'evil')
    if not (z and f and z['n']<v['n']):return False
    u=ptr(r,'_1');k,o,b=lookup(r,u)
    if not k or lookup(v,u)[:2]!=(k,o):return False
    exposure=[m['n'] for m in ctx.rows[r['n']:z['n']] if 'PointerExposeProvenance' in m['step'] or 'expose_provenance' in m['step']]
    slots=[]
    for m in ctx.rows[r['n']+1:]:
        for a in m['access']:
            if a[1] not in ('read','write') or a[3:5]!=[0,8]:continue
            obj=m['memory'].get(a[2])
            if obj and obj[0]=='Machine(Global)' and obj[1]==8:
                slots.append([m['n'],a[2],a[1],integer(obj[-1],8)])
    refs=references(ctx,'evil',u)
    reads=[m['n'] for m in ctx.rows[v['n']+1:f['n']+1] if any(a[1:5]==['read',k,o,4] for a in m['access'])]
    ctx.note(r,source=[k,o,u],exposure=exposure,global_access=slots,refs=refs,reads=reads)
    for step,key,op,val in slots:
        if step>z['n'] or op!='write' or val!=u:continue
        used=any(v['n']<j<=f['n'] and s==key and t=='read' and w==u for j,s,t,w in slots)
        changes=[w for j,s,t,w in slots if j>f['n'] and s==key and t=='write']
        if used and changes and changes[-1]==0 and exposure and (refs or reads):return True
    return False

def evaluate(ctx,p):
    if ctx.kind!='entry':return client_result(ctx,p)
    return dict(operation=bool({40:workers_access,64:project,76:storage,77:registered}[p['case']](ctx)))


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
