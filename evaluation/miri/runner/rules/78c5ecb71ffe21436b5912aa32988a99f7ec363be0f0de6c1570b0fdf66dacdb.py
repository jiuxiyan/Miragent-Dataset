from v2trace import *
def threads(ctx):
    workers={};born={};waits=[];scopes=[];keys={};count=0
    for x in ctx.calls:
        tid=x['thread'];end=ctx.ret(x)
        if not tid or not end:continue
        if tid not in workers:workers[tid]=[x['n'],end['n']]
        else:workers[tid][1]=max(workers[tid][1],end['n'])
    for r,z,k,s in ctx.assigned(r'::(?:spawn|spawn_scoped|scope|join)(?:::<.*>)?\('):
        if '::scope::' in s or re.search(r'::scope(?:$|\()',s):
            scopes.append([r['thread'],r['n'],z['n']]);continue
        if '::spawn'in s:
            count+=1;h=octets(z,k)
            if not h:continue
            child=integer(h[-16:],8)
            if child not in workers and '::spawn_scoped'in s:
                nested=[v for v in workers if v not in born and workers[v][0]>=r['n']]
                if nested:child=min(nested)
            if child not in workers or child in born:continue
            born[child]=[r['thread'],r['n'],z['n']]
            keys[h]=child
        elif '::join('in s:
            m=re.search(r'::join\((?:move|copy) (_\d+)\)',s)
            h=octets(r,m[1]) if m else None;child=keys.get(h)
            if child and workers[child][1]<z['n']:
                waits.append([child,r['thread'],z['n']])
    for tid,(a,b)in workers.items():
        if tid in born and not any(v[0]==tid for v in waits):
            scope=next((s for s in scopes if s[0]==born[tid][0] and s[1]<born[tid][1]<=a<=b<s[2]),None)
            if scope:waits.append([tid,scope[0],scope[2]])
    done=bool(workers) and set(born)==set(workers)=={w[0]for w in waits}and count==len(workers)
    ctx.note(ctx.rows[-1],workers=[[t,*ab]for t,ab in workers.items()],spawned=[[t,*ab]for t,ab in born.items()],joined=waits,scopes=scopes)
    return workers,born,waits,done
def joined(born,waits,left,right,until):
    return any(t==left and n<=until and (owner==right or (right in born and born[right][0]==owner and n<born[right][1]))for t,owner,n in waits)
def argnames(s):
    return re.findall(r'(?:move |copy )(_\d+)',s)
def sync_ops(ctx):
    ops=[]
    for r,z,k,s in ctx.assigned(r'Atomic(?:Ptr|Bool|Usize|Isize|U\d+|I\d+).*::(?:store|swap|load|fetch_add|compare_exchange(?:_weak)?)\('):
        t=r['thread'];m=re.search(r'::(load|store|swap|fetch_add|compare_exchange(?:_weak)?)\(',s);args=argnames(s)
        if not m or len(args)<2:continue
        op=m[1];ty=local(r,args[0])[0]or''
        if '::atomic::Atomic'not in ty:continue
        a=ptr(r,args[0]);key,o,b=lookup(z,a)
        if not key:continue
        events=[e[1]for e in z['access'] if e[0]==t and e[2:4]==[key,o]]
        width=next((e[4]for e in z['access']if e[0]==t and e[2:4]==[key,o]and e[1]in ('read','write')),None)
        if not width:continue
        old=lookup(r,a)[2];before=integer(old,width);after=integer(b,width)
        order=num(r,args[-2] if 'compare_exchange'in op and 'write'in events else args[-1])
        returned=octets(z,k)or''
        if 'compare_exchange'in op:returned=returned[-width*2:]
        loaded=integer(returned,width) if op!='store' else None
        ops.append(dict(n=r['n'],end=z['n'],thread=t,kind=op,ty=ty,key=key,offset=o,width=width,access=events,order=order,before=before,after=after,result=loaded))
    return ops
def release(o):return o in (1,3,4)
def acquire(o):return o in (2,3,4)


def evaluate(ctx,p):
    workers,born,waits,done=threads(ctx)
    events=[a for a in sync_ops(ctx)if a['ty'].endswith('::AtomicU32') and a['kind']=='store' and 'write'in a['access'] and a['width']==4]
    for r in ctx.rows:
        z=ctx.after(r)
        if not z:continue
        m=re.search(r'^\(\*(_\d+)\) = |::write(?:::<.*>)?\((?:move|copy) (_\d+)',r['step'])
        if not m:continue
        v=m[1]or m[2]
        if not (local(r,v)[0]or'').endswith('u32'):continue
        a=ptr(r,v);key,o,b=lookup(r,a);t=r['thread']
        if not key or not any(e[:5]==[t,'write',key,o,4]for e in z['access']):continue
        events.append(dict(n=r['n'],end=z['n'],key=key,offset=o,before=integer(b,4),after=integer(lookup(z,a)[2],4),thread=t,kind='plain'))
    events.sort(key=lambda x:x['n']);active=False;identity=ordered=state=False
    if len(events)==2:
        x,y=events;u,v=x['thread'],y['thread'];key=x['key']
        active=u!=v and (u in workers or v in workers)and (not p['two']or (u in workers and v in workers))
        base=ctx.rows[x['end']]['memory'][key]
        identity=(key,x['offset'])==(y['key'],y['offset'])and not any(x['n']<r['n']<=y['end'] and any(e[1:3]==['deallocation',key]for e in r['access'])for r in ctx.rows)
        both=x['kind']==y['kind']=='store'
        eternal=base[0]=='Machine(Global)'and both and not p['two']
        hb=joined(born,waits,u,v,y['n'])
        ordered=bool((done or eternal)and(hb or(both and not p['two'])))
        state=x['before']in ((0,None)if eternal else (0,))and y['before']==x['after']
        seq=[x['after'],y['after']]
        if hb or p['two']:state=state and seq==[32,64]
        else:state=state and seq in ([32,64],[64,32]) and (u if seq[0]==32 else v)!=0
        ctx.note(ctx.rows[-1],word=[key,x['offset']],participants=[u,v],stores=seq,observed=[x['before'],y['before']],atomic=both,joined=hb,static_storage=eternal)
    if ctx.kind=='entry':return dict(task=active)
    return dict(identity=identity,completed=ordered,updates=state)

