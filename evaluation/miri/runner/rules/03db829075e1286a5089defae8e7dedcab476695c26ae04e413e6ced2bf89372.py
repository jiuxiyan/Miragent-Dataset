from v2trace import *

def call(ctx,name):
    matches=ctx.frame(name)
    if len(matches)!=1:return None,None
    return matches[0],ctx.ret(matches[0])

def references(ctx,fn,addr0):
    vals=[]
    for r,z,k,s in ctx.assigned(r"^&(?:mut )?\(\*_|::as_(?:ref|mut)(?:::<'_>)?\("):
        if r['fn']!=fn:continue
        ty=local(z,k)[0] or ''
        if (ty.startswith('&') or 'Option<&' in ty) and ptr(z,k)==addr0:
            vals.append([r['n'],s,ty,addr0])
    return vals

def storage(ctx):
    r,z=call(ctx,r"make_ref(?:::<'_>)?")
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
    if not k or not u:return False
    # No arguments enter evil. Its first frame therefore cannot establish storage identity.
    restored=[m['n'] for m,e,j,s in ctx.assigned('PointerWithExposedProvenance|with_exposed_provenance')
              if m['fn']=='evil' and ptr(e,j)==u and local(e,j)[0] in ('*mut i32','*const i32')]
    exposure=[m['n'] for m in ctx.rows[r['n']:z['n']] if 'PointerExposeProvenance' in m['step'] or 'expose_provenance' in m['step']]
    slots=[]
    for m in ctx.rows[r['n']+1:]:
        for a in m['access']:
            if a[1] not in ('read','write') or a[3:5]!=[0,8]:continue
            obj=m['memory'].get(a[2])
            if obj and obj[0]=='Machine(Global)' and obj[1]==8:
                slots.append([m['n'],a[2],a[1],integer(obj[-1],8)])
    refs=[]
    for hit in references(ctx,'evil',u):
        # Establish allocation and offset on the step where a typed reference actually exists.
        after=ctx.after(ctx.rows[hit[0]])
        if after is not None and lookup(after,u)[:2]==(k,o):refs.append(hit)
    reads=[m['n'] for m in ctx.rows[v['n']+1:f['n']+1] if any(a[1:5]==['read',k,o,4] for a in m['access'])]
    ctx.note(r,source=[k,o,u],exposure=exposure,restored=restored,global_access=slots,refs=refs,reads=reads)
    for step,key,op,val in slots:
        if step>z['n'] or op!='write' or val!=u:continue
        used=any(v['n']<j<=f['n'] and s==key and t=='read' and w==u for j,s,t,w in slots)
        changes=[w for j,s,t,w in slots if j>f['n'] and s==key and t=='write']
        sites=reads+[hit[0] for hit in refs]
        linked=any(v['n']<j<=cast<site<=f['n'] and s==key and t=='read' and w==u
                   for j,s,t,w in slots for cast in restored for site in sites)
        if used and linked and changes and changes[-1]==0 and exposure:return True
    return False

def evaluate(ctx,p):
    if ctx.kind!='entry':return client_result(ctx,p)
    return dict(operation=bool({76:storage,77:registered}[p['case']](ctx)))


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
