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
    registrations=ctx.frame('fun1');uses=ctx.frame('fun2')
    linked=[]
    for call in uses:
        prior=[x for x in registrations if ctx.ret(x) and ctx.ret(x)['n']<call['n']]
        if not prior:continue
        f=prior[-1];z=ctx.ret(f)
        a=ptr(f,'_1');key,off,b=lookup(f,a)
        source=static_source(ctx,call);live=read_positions(ctx,call)
        writes=[[r['n'],e[2]] for r in ctx.rows[f['n']+1:z['n']+1]
                for e in r['access'] if e[1]=='write' and e[3:5]==[0,8] and e[2] in r['memory']
                and r['memory'][e[2]][0]=='Machine(Global)' and integer(r['memory'][e[2]][-1],8)==a]
        same=bool(key and live and source and writes and
                  all([ad,k,o]==[a,key,off] and any(ix<n and x==ad and g==writes[-1][1] for ix,g,x in source)
                      for n,ad,k,o,_ in live))
        before=[]
        if ctx.kind=='entry':
            for r in ctx.rows[:f['n']]:
                if r['fn']!='main' or not re.search(r'^\(\*_\d+\) = |::write(?:::<.*>)?\(',r['step']):continue
                end=ctx.after(r)
                if end and any(e[:5]==[0,'write',key,off,1] for e in end['access']):
                    before.append([r['n'],integer(lookup(end,a)[2],1)])
            same=same and bool(before and before[-1][1]==integer(b,1)==2)
        linked.append(same)
        ctx.note(call,registration=f['n'],argument=[a,key,off],slot_writes=writes,slot_reads=source,
                 byte_writes=before,reads=live)
    if ctx.kind=='entry':
        return dict(operation=bool(len(uses)==len(linked)==1 and all(linked)))
    result=client_result(ctx,p)
    result['outcome']=result['outcome'] and len(uses)==len(linked)==3 and all(linked)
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
