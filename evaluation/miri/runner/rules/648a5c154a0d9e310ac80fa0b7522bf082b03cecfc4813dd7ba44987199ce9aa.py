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
    workers,born,waits,done=threads(ctx);ops=sync_ops(ctx)
    width=p['width'];byte=width==1;word=ctx.rows[0]['_word']
    pubs=[x for x in ops if 'AtomicPtr'in x['ty'] and x['after'] and x['width']==word and 'write'in x['access']and not x['before']]
    entry=shared=ordered=observed=False
    for pub in pubs:
        point=ctx.rows[pub['end']];a=pub['after'];key,o,b=lookup(point,a)
        if not key or o!=0 or point['memory'][key][:2]!=['Stack',width]:continue
        initialization=[(r['n'],e[0])for r in ctx.rows[:pub['n']+1]for e in r['access'] if e[1:5]==['write',key,0,width]]
        if not initialization:continue
        first,owner=initialization[0]
        producer=pub['thread'];seen=integer(b,width)
        candidates=[x for x in ops if x['n']>pub['n'] and x['key']==pub['key'] and x['result']==a and 'read'in x['access'] and x['thread']!=producer and x['thread']in workers]
        if not candidates:continue
        got=candidates[0];t=got['thread']
        stores=[]
        for r in ctx.rows[got['end']:]:
            z=ctx.after(r)
            if not z or r['thread']!=t:continue
            m=re.search(r'^\(\*(_\d+)\) = |::write(?:::<.*>)?\((?:move|copy) (_\d+)',r['step'])
            if not m:continue
            arg=m[1]or m[2];ad=ptr(r,arg);obj,start,_=lookup(r,ad)
            if not obj or not any(e[:5]==[t,'write',obj,start,width]for e in z['access']):continue
            stores.append((r['n'],z['n'],obj,start,integer(lookup(z,ad)[2],width)))
        if not stores:continue
        n,end,target,off,value=stores[0]
        entry=producer!=t and t in workers and len(workers)>0
        initialized=first
        if byte:
            # Locals can be immediate scalars until the first address-taking statement.
            for r,z,k,s in ctx.assigned('^&(?:raw )?mut _'):
                if r['thread']!=owner or ptr(z,k)!=a or r['n']>pub['n']:continue
                v=re.findall(r'_\d+',s)[0]
                prior=[u['n'] for u,y,l,rhs in ctx.assigned('.*') if l==v and u['fn']==r['fn'] and u['thread']==owner and u['n']<r['n']and num(y,l)==0]
                if prior:initialized=max(prior)
        shared=target==key and off==0 and seen==0 and len(stores)==1 and got['offset']==pub['offset']
        if byte:shared=shared and owner==producer==0 and len(workers)==1 and point['memory'][pub['key']][0]=='Machine(Global)'
        reads=[r['n'] for r in ctx.rows[end:] if any(e[:5]==[owner,'read',key,0,width]for e in r['access'])]
        gone=[r['n'] for r in ctx.rows if any(e[:3]==[owner,'deallocation',key]for e in r['access'])]
        bound=reads[0] if reads else gone[0] if gone else -1
        delivered=(release(pub['order'])and acquire(got['order']))or(t in born and born[t][0]==owner and initialized<born[t][1])
        finish=joined(born,waits,t,owner,bound)
        ack=any(n<x['n']<y['n']<bound and x['thread']==t and y['thread']==owner and 'write'in x['access']and 'read'in y['access'] and x['key']==y['key'] and x['after']==y['result'] and release(x['order']) and acquire(y['order'])for x in ops for y in ops)
        ordered=bool(done and delivered and (finish or ack) and len(gone)==1 and n<gone[0])
        if byte:ordered=ordered and any(x['key']==pub['key']and x['n']>=got['n']and 'write'in x['access']and x['after']==0 for x in ops)
        observed=value==p['value']and all(integer(r['memory'][key][-1],width)==value for r in ctx.rows[end:gone[0] if gone else None]if key in r['memory'])
        if p['readback']:observed=observed and bool(reads) and all(n<j<gone[0]for j in reads) if gone else False
        ctx.note(ctx.rows[n],producer=producer,owner=owner,accessor=t,slot=pub['key'],variable=key,initialization=initialized,initial=seen,write=target,offset=off,value=value,owner_reads=reads,retired=gone,delivered=delivered,acknowledged=ack,waited=finish)
        break
    if ctx.kind=='entry':return dict(cross_thread=entry)
    return dict(object=shared,ordered=ordered,observed=observed)

