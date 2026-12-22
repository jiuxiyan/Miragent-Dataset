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


def handshake(ctx,ops,left,right):
    a,b=left['thread'],right['thread'];lo=left['end'];hi=right['n']
    for x in ops:
        if x['thread']!=a or x['n']<lo or not release(x['order'])or 'write'not in x['access']:continue
        if any(y['thread']==b and x['end']<=y['n']<hi and acquire(y['order']) and y['result']==x['after'] and y['key']==x['key']and y['offset']==x['offset']for y in ops):
            return True
    send=[];recv=[];locks={}
    for r,z,k,s in ctx.assigned(r'::(?:send|recv|lock)\('):
        t=r['thread'];v=argnames(s)
        if not v:continue
        if '::send('in s and a==t and lo<=r['n']<hi:send.append(r['n'])
        if '::recv('in s and b==t and lo<z['n']<=hi:recv.append(z['n'])
        if '::lock('in s and t in (a,b):
            addr0=ptr(r,v[0]);limit=lo if t==a else hi
            if addr0 and z['n']<=limit:locks[t]=(addr0,z['n'])
    if send and recv and min(send)<max(recv):return True
    return a in locks and b in locks and locks[a][0]==locks[b][0] and lo<locks[b][1]

def evaluate(ctx,p):
    workers,born,waits,done=threads(ctx);ops=sync_ops(ctx);copies=[];barriers=[]
    for r,z,k,s in ctx.assigned(r'::read(?:\(|::)|::wait\('):
        args=argnames(s)
        if not args:continue
        a=ptr(r,args[0]);key,o,b=lookup(r,a);t=r['thread']
        if '::wait('in s and 'Barrier'in s:barriers.append([r['n'],z['n'],t,a]);continue
        if not (local(z,k)[0]or'').endswith('::AtomicI32'):continue
        if any(e[:5]==[t,'read',key,o,4]for e in z['access']):
            copies.append([r['n'],t,key,o,integer(b,4),integer(octets(z,k),4)])
    updates=[x for x in ops if x['thread']and 'AtomicI'in x['ty']and 'read'in x['access'] and x['kind']in ('swap','compare_exchange','compare_exchange_weak')]
    reads=[x for x in ops if x['thread']and 'AtomicI32'in x['ty']and x['kind']=='load']
    active=bool(len(workers)==2 and len(copies)==len(reads)==1 and updates)
    shape=sync=state=False
    if active:
        c=copies[0];w=updates[-1];v=reads[0];tid=w['thread'];uid=v['thread']
        shape=done and c[1]==tid!=uid and c[2]==w['key']==v['key'] and c[3]==w['offset']==v['offset'] and w['width']in (1,4)and v['width']==4 and c[0]<w['n']<v['n']
        shape=shape and all(x['thread']==tid and x['key']==w['key'] and x['offset']==w['offset'] and x['width']==w['width'] and 'write'not in x['access'] and x['kind']=='compare_exchange_weak'and x['before']==x['result']==x['after']==0 and c[0]<x['n']<w['n'] for x in updates[:-1])
        barrier=any(w['n']<x and j==tid and l==uid and y<v['n'] and address==other and x<y for x,_,j,address in barriers for _,y,l,other in barriers)
        sync=joined(born,waits,tid,uid,v['n']) or handshake(ctx,ops,w,v) or barrier
        state='write'in w['access'] and c[4]==c[5]==w['before']==w['result']==0 and w['after']==v['before']==v['result']==1
        ctx.note(ctx.rows[-1],snapshot=c,attempts=updates,update=w,read=v,ordered=sync,barrier=barrier)
    if ctx.kind=='entry':return dict(accesses=active)
    return dict(storage=shape,sync=sync,visible=state)

