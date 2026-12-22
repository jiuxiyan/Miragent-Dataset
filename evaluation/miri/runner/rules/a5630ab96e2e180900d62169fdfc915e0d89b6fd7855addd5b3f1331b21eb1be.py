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
            if 'Result<' in (local(z,k)[0]or''):
                handles=[octets(q,j) for m,q,j,expr in ctx.assigned(r'::unwrap\(')
                         if m['thread']==r['thread']and m['fn']==r['fn']and m['n']>=z['n']
                         and 'JoinHandle<'in (local(q,j)[0]or'')and k in argnames(expr)]
                if handles:h=handles[0]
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
    width=ctx.rows[0]['_word'];ops=sync_ops(ctx)
    ai=[x for x in ops if x['ty'].endswith('::AtomicUsize') and x['width']==width]
    services=[]
    for f in ctx.frame('static_uninit_atomic'):
        z=ctx.ret(f)
        if not z or not (local(z,'_0')[0]or'').endswith('::AtomicUsize'):continue
        address=ptr(z,'_0',width)
        if address is None:continue
        key,off,b=lookup(z,address)
        services.append([f['n'],z['n'],address,key,off,integer(b,width)])
    if p.get('round_trip'):
        words=sample(ctx,4)
        expected=[2**64-1,2**63,0]
        called=len(services)==1 and len(ai)==7
        if called:
            target=services[0][2]
            called=all(x['thread']==0 and x['order']==0 and x['n']>services[0][1]
                       and lookup(ctx.rows[x['end']],target)[:2]==(x['key'],x['offset'])for x in ai)
        before=bool(called and len(words)==4 and ai[0]['kind']=='load'and 'read'in ai[0]['access']and ai[0]['result']==(words[0]%(2**64)))
        roundtrip=bool(before and words[1:]==[-1,-(2**63),0]and all(
          x['kind']=='store'and 'write'in x['access']and y['kind']=='load'and 'read'in y['access']and
          x['after']==y['result']==v for x,y,v in zip(ai[1::2],ai[2::2],expected)))
        ctx.note(ctx.rows[-1],api=services,operations=ai)
        return dict(initialized=before,roundtrip=roundtrip)
    workers,born,waits,done=threads(ctx)
    rounds=[]
    for f in ctx.frame('relaxed'):
        z=ctx.ret(f)
        if not z or f['thread']!=0:continue
        lo=f['n'];hi=z['n']
        service=[q for q in services if lo<q[0]<q[1]<hi]
        local_ops=[x for x in ai if lo<x['n']<hi]
        stores=[x for x in local_ops if x['kind']=='store'and 'write'in x['access']]
        loads=[x for x in local_ops if x['kind']=='load'and 'read'in x['access']]
        if len(service)!=1 or len(local_ops)!=2 or len(stores)!=1 or len(loads)!=1:continue
        st,ld=stores[0],loads[0];a,b=st['thread'],ld['thread'];row=service[0]
        pair=bool(a!=b and a in workers and b in workers and all(
             t in born and born[t][0]==0 and row[1]<born[t][1]<workers[t][0]<=x['n']<x['end']<=workers[t][1]<hi
             and joined(born,waits,t,0,hi)for t,x in [(a,st),(b,ld)]))
        same=all(lookup(ctx.rows[x['end']],row[2])[:2]==(x['key'],x['offset']) for x in [st,ld])
        first=row[5]
        if first is None:
            earlier=min(local_ops,key=lambda x:x['n'])
            first=earlier['before']
            if first is None and row[3]is None and ctx.rows[earlier['end']]['memory'][earlier['key']][0]=='Machine(Global)':
                # The first access may materialize a static allocation. Do not infer an unseen initial value.
                first=ld['result'] if ld['n']<st['n'] else None
        stable=bool(ld['result']is not None and (first is None and row[3]is None or ld['result']in (first,1)))
        rounds.append([pair and same,st['order']==ld['order']==0,st['after']==1,stable])
        ctx.note(f,api=row,write=st,load=ld,before=first,finished=hi,pair=pair,same=same)
    complete=bool(done and len(rounds)==len(services)==len(ctx.frame('relaxed'))==100 and len(workers)==len(ai)==200)
    if ctx.kind=='entry':return dict(parallel=complete and all(x[0]for x in rounds))
    return {key:complete and all(x[j]for x in rounds)for j,key in enumerate(['handoff','ordering','published','allowed'])}

def sample(ctx,n):
    calls=ctx.frame('r27_capture')
    if len(calls)!=1 or not ctx.ret(calls[0]):return []
    f=calls[0];args=['_'+str(j+1)for j in range(n)]
    vals=[integer(octets(f,k),8,True) for k in args if local(f,k)[0]=='i64']
    ctx.note(f,words=vals)
    return vals
