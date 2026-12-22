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
    word=ctx.rows[0]['_word'];workers,born,waits,done=threads(ctx)
    ops=sync_ops(ctx);stack=p['stack'];writing=p['write']
    puts=[a for a in ops if a['thread'] and 'AtomicPtr' in a['ty'] and 'write'in a['access'] and a['after'] and a['width']==word]
    active=linked=ordered=lifetime=effect=False
    for a in puts:
        prod=a['thread'];ad=a['after'];pub=ctx.rows[a['end']];key,o,b=lookup(pub,ad)
        if not key or o!=0 or pub['memory'][key][1]!=word:continue
        allocation=pub['memory'][key][0];owned=allocation==('Stack' if stack else 'Machine(Rust)')
        starts=[r['n']for r in ctx.rows[:a['n']]if r['thread']==prod and any(x[0]==prod and x[1:5]==['write',key,0,word] for x in r['access'])]
        if not stack:
            starts=[r['n'] for r,z,k,s in ctx.assigned('::into_raw') if 'Box' in s and r['thread']==prod and r['n']<a['n'] and ptr(z,k)==ad]
        for b1 in ops:
            cons=b1['thread']
            if not cons or prod==cons or b1['n']<=a['n'] or b1['key']!=a['key'] or 'read'not in b1['access'] or not b1['result']:continue
            # The entry includes an actual typed worker read or write. Address attribution is tested independently.
            actions=[]
            for r in ctx.rows[b1['end']:]:
                if r['thread']!=cons:continue
                z=ctx.after(r)
                if not z:continue
                s=r['step'];m=re.match(r'(_\d+) = (.*)',s);rhs=m[2] if m else s
                if writing:
                    l=re.search(r'^\(\*(_\d+)\) = |::write(?:::<.*>)?\((?:move|copy) (_\d+)',rhs)
                else:
                    l=re.search(r'^(?:copy|move) \(\*(_\d+)\)|::(?:read|clone)(?:::<.*>)?\((?:move|copy) (_\d+)',rhs)
                    if not m or (local(z,m[1])[0] not in ('std::mem::MaybeUninit<usize>','core::mem::MaybeUninit<usize>') if not stack else local(z,m[1])[0]!='usize'):continue
                if not l:continue
                arg=l[1]or l[2];src=ptr(r,arg);k0,o0,d0=lookup(r,src)
                if not k0 or not any(e[:5]==[cons,'write' if writing else 'read',k0,o0,word] for e in z['access']):continue
                val=lookup(z,src)[2]if writing else octets(z,m[1])
                actions.append((r['n'],k0,src,d0,val))
            if not actions:continue
            active=len(workers)==2 and bool(starts) and prod in workers and cons in workers
            n,k0,src,old,val=actions[0]
            linked=owned and b1['result']==ad and k0==key and src==ad and a['offset']==b1['offset'] and a['before']==0
            ordered=joined(born,waits,prod,cons,b1['n'])or(release(a['order']) and acquire(b1['order'])and b1['before']==ad)
            dealloc=[[r['n'],e[0]] for r in ctx.rows for e in r['access'] if e[1:3]==['deallocation',key]]
            after=dealloc[0][0]if len(dealloc)==1 else -1
            lifetime=done and after>n and dealloc[0][1]==(prod if stack else 0)
            if stack:
                # Acknowledgment may use the pointer itself, a second flag, or a join.
                ack=any(n<x['n']<y['n']<after and x['thread']==cons and y['thread']==prod and 'write'in x['access'] and 'read'in y['access'] and x['key']==y['key'] and x['after']==y['result'] and release(x['order']) and acquire(y['order'])for x in ops for y in ops)
                lifetime=lifetime and (ack or joined(born,waits,cons,prod,after))
            else:
                lifetime=lifetime and all(t<after for _,_,t in waits)
            if writing:
                effect=integer(val,word)==p['value'] and all(integer(r['memory'][key][-1],word)==p['value']for r in ctx.rows[n+1:after]if key in r['memory'])
            else:
                effect=bool(val)and val[:2*word]==old[:2*word]==b[:2*word]and (not stack or integer(val,word)==p['value'])
            ctx.note(ctx.rows[n],object=key,publisher=prod,consumer=cons,slot=a['key'],published=ad,received=b1['result'],access=k0,operation=n,old=old,transferred=val,ordered=ordered,cleanup=dealloc)
            break
        if active:break
    if ctx.kind=='entry':return dict(publication=active)
    return dict(same_object=linked,synchronization=ordered,lifetime=lifetime,payload=effect)

