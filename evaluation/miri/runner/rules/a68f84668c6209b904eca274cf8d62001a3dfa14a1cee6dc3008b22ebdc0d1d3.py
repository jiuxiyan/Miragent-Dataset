from v2trace import *
def evaluate(ctx,p):
    entries=ctx.frame('inner');traces=[]
    for r in entries:
        z=ctx.ret(r)
        if not z:continue
        a=ptr(r,'_1');key,o,raw=lookup(r,a)
        if not key:continue
        nested=[]
        for c in ctx.calls:
            if not r['n']<c['n']<z['n']:continue
            q=ctx.ret(c)
            if not q or q['n']>=z['n']:continue
            for name in ('_1','_2'):
                if local(c,name)[0] not in ('&mut i32','*mut i32'):continue
                b=ptr(c,name);obj,offset,_=lookup(c,b)
                if not obj:continue
                writes=[row['n'] for row in ctx.rows[c['n']+1:q['n']+1]
                        if any(e[:5]==[0,'write',obj,offset,4] for e in row['access'])]
                if writes:nested.append([c['fn'],obj,offset,writes])
        free=[m['n'] for m in ctx.rows if any(e[1:3]==['deallocation',key] for e in m['access'])]
        before=integer(raw,4,True);after=integer(lookup(z,a)[2],4,True)
        heap=r['memory'][key][0]=='Machine(Rust)'
        lifetime=bool(before is not None and after is not None and all(t>z['n'] for t in free)
                      and (not heap or len(free)==1))
        direct=bool(nested and all(item[1:3]==[key,o] for item in nested))
        ctx.note(r,argument=[key,o],initial=before,final=after,callbacks=nested,heap=heap,released=free,ret=z['n'])
        traces.append((bool(nested),direct,lifetime))
    if ctx.kind=='entry':
        return dict(operation=len(entries)==len(traces)==1 and traces[0][0] and traces[0][2])
    result=client_result(ctx,p)
    result['outcome']=result['outcome'] and len(traces)==2 and all(same and lifetime for _,same,lifetime in traces)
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
