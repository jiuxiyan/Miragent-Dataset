from v2trace import *
def read_positions(ctx,c):
    # A byte read or a reborrow of a genuine initialized byte at its original address.
    z=ctx.ret(c);out=[]
    if not z:return out
    for r in ctx.rows[c['n']:z['n']]:
        if r['fn']!=c['fn']:continue
        after=ctx.after(r)
        if not after:continue
        s=r['step']
        m=re.match(r'(_\d+) = (.*)',s)
        if not m:continue
        rhs=m[2]
        if not re.search(r'^(?:copy |move |&)\(\*|::read(?:::<.*>)?\(|::as_ref(?:::<.*>)?\(',rhs):continue
        args=re.findall(r'_\d+',rhs)
        if not args:continue
        a=ptr(r,args[0]);key,o,data=lookup(r,a)
        if not key:key,o,data=lookup(after,a)
        if not key or integer(data,1) is None:continue
        if '::as_ref' in rhs or rhs.startswith('&'):
            if ptr(after,m[1])!=a:continue
        elif not any(e[:5]==[r['thread'],'read',key,o,1] for e in after['access']):continue
        elif integer(octets(after,m[1]),1)!=integer(data,1):continue
        out.append([r['n'],a,key,o,integer(data,1)])
    return out
def static_source(ctx,c):
    z=ctx.ret(c)
    if not z:return []
    slots=[]
    for r in ctx.rows[c['n']+1:z['n']+1]:
        for t,mode,key,o,width,*_ in r['access']:
            if t!=c['thread'] or mode!='read' or width!=8 or key not in r['memory']:continue
            kind,size,_,*extra=r['memory'][key]
            if kind=='Machine(Global)' and size==8:
                # Memory hooks are reported on the row after the actual load.
                slots.append([r['n']-1,key,integer(extra[-1][2*o:],8)])
    return slots

def evaluate(ctx,p):
    entries=[c for c in ctx.calls if 'drop' in c['fn'] and local(c,'_1')[0]=='&mut HasDrop']
    traces=[]
    for c in entries:
        pos=read_positions(ctx,c);source=static_source(ctx,c)
        releasing=[r['n'] for r,z,k,s in ctx.assigned(r'::drop_in_place|::drop\b')
                   if r['n']<c['n']<z['n'] and 'HasDrop' in s]
        matched=bool(releasing and pos and source and all(any(j<n and ad==a for j,_,ad in source) for n,a,*_ in pos))
        traces.append(matched)
        ctx.note(c,destructor=ptr(c,'_1'),drops=releasing,slots=source,targets=pos)
    if ctx.kind=='entry':
        return dict(operation=len(traces)==1 and traces[0])
    result=client_result(ctx,p)
    result['outcome']=result['outcome'] and len(traces)==2 and all(traces)
    return result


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
