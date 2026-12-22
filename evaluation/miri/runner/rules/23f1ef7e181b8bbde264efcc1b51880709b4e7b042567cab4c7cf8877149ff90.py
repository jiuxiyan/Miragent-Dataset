from v2trace import *
def evaluate(ctx,p):
    calls=[];w=ctx.rows[0]['_word']
    for f in ctx.frame('inner'):
        end=ctx.ret(f)
        if not end or local(f,'_1')[0]!='&mut i32' or local(f,'_2')[0]!='fn(usize)':continue
        x=ptr(f,'_1',w);key,off,data=lookup(f,x)
        if key is None:continue
        target=ptr(f,'_2',w);dispatch=[]
        start=f['n'];stop=end['n']
        for m in ctx.rows[start:stop]:
            if m['fn']!='inner':continue
            call=re.match(r'^_\d+ = (?:copy |move )?(_\d+)\((?:copy|move) (_\d+)\) -> ',m['step'])
            if not call or local(m,call[1])[0]!='fn(usize)' or not target or ptr(m,call[1],w)!=target:continue
            z=ctx.after(m)
            if not z or z['n']>stop:continue
            supplied=num(m,call[2])
            reached=[]
            for entry in ctx.calls:
                if not m['n']<entry['n']<z['n'] or entry['thread']!=f['thread']:continue
                arg='_2' if '{closure'in entry['fn'] else '_1'
                last=ctx.ret(entry)
                if last and last['n']<z['n'] and local(entry,arg)[0]=='usize' and num(entry,arg)==supplied:
                    reached.append([entry['n'],entry['fn'],last['n']])
            if reached:dispatch.append([m['n'],z['n'],supplied,reached])
        freed=[r['n']for r in ctx.rows if any(e[1:3]==['deallocation',key]for e in r['access'])]
        all_freed=[e for e in ctx.access if e[1:3]==['deallocation',key]]
        live=lookup(end,x)[:2]==(key,off) and not any(n<=stop for n in freed)
        if f['memory'][key][0]=='Machine(Rust)':live=live and len(all_freed)==1
        before=integer(data,4,True);after=integer(lookup(end,x)[2],4,True)
        calls.append((bool(dispatch),len(dispatch)==1 and dispatch[0][2]==x,live,before,after))
        ctx.note(f,slot=[key,off,x],before=before,after=after,callback=target,invocations=dispatch,end=stop,free=freed,live=live)
    if ctx.kind=='entry':
        return dict(invoke=bool(calls)and all(x[0]and x[2]and x[3]is not None and x[4]is not None for x in calls))
    measured=sample(ctx,4)
    return dict(forward=len(calls)==2 and all(x[1] for x in calls)and measured[:2]==[2,2],
                lifetime=len(calls)==2 and all(x[2] for x in calls)and [x[3:] for x in calls]==[(-2147483648,-2147483648),(2147483647,2147483647)]and measured[2:]==[-2147483648,2147483647])

def sample(ctx,n):
    calls=ctx.frame('r27_capture')
    if len(calls)!=1 or not ctx.ret(calls[0]):return []
    f=calls[0];args=['_'+str(j+1)for j in range(n)]
    vals=[integer(octets(f,k),8,True) for k in args if local(f,k)[0]=='i64']
    ctx.note(f,words=vals)
    return vals
