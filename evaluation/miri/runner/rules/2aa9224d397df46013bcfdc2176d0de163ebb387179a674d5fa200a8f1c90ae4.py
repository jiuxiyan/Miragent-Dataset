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
    word=ctx.rows[0]['_word'];workers,born,waits,done=threads(ctx);ops=sync_ops(ctx)
    events=[]
    for a in ops:
        if not a['thread'] or 'AtomicUsize'not in a['ty'] or a['width']!=word:continue
        read=a['kind']=='load'or(a['kind']=='fetch_add'and a['result']==a['after'])
        if not read and 'write'not in a['access']:continue
        events.append(dict(a,atomic=True,read=read))
    for r in ctx.rows:
        z=ctx.after(r);t=r['thread']
        if not t or not z:continue
        s=r['step'];m=re.match(r'(_\d+) = (.*)',s);rhs=m[2]if m else s
        w=re.search(r'^\(\*(_\d+)\) = |::write(?:::<.*>)?\((?:move|copy) (_\d+)',rhs)
        l=re.search(r'^(?:copy|move) \(\*(_\d+)\)|::read(?:::<.*>)?\((?:move|copy) (_\d+)',rhs)
        if not w and not(l and m and local(z,m[1])[0]=='usize'):continue
        x=w or l;v=x[1]or x[2]
        if not (local(r,v)[0]or'').endswith(('usize','AtomicUsize')):continue
        a=ptr(r,v);key,o,b=lookup(r,a)
        if not key or not any(e[:5]==[t,'write'if w else'read',key,o,word]for e in z['access']):continue
        events.append(dict(n=r['n'],end=z['n'],thread=t,key=key,offset=o,width=word,before=integer(b,word),after=integer(lookup(z,a)[2],word),result=None if w else num(z,m[1]),atomic=False,read=not w,order=None))
    events.sort(key=lambda x:x['n'])
    rd=[a for a in events if a['read']];wr=[a for a in events if not a['read']]
    active=len(workers)==2 and len(events)==2 and {a['thread']for a in events}==set(workers) and len(wr)==(2 if p['both']else 1)
    if ctx.kind=='entry':return dict(workers=active)
    target=sync=effect=False
    if active:
        a,b=events;key=a['key'];o=a['offset']
        target=(key,o)==(b['key'],b['offset'])and a['before']==0 and done
        if p['atomic_read']:target=target and rd[0]['atomic']
        if p['atomic_write']:target=target and wr[0]['atomic']
        if p['seq']:target=target and wr[0]['order']==4
        both=a['atomic']and b['atomic'];ordering=joined(born,waits,a['thread'],b['thread'],b['n'])or handshake(ctx,ops,a,b)
        sync=bool(ordering or (both and not p['ordered']))
        last=next((integer(r['memory'][key][-1][2*o:],word)for r in reversed(ctx.rows)if key in r['memory'] and r['n']>=b['end']),None)
        values=[w['after']for w in wr];effect=sorted(values,key=lambda x:-1 if x is None else x)==p['values']and last==values[-1]
        if rd:
            value=rd[0]['result'];effect=effect and value in (0,32)
            if ordering or both and a['order']==b['order']==4:effect=effect and value==(0 if a['read']else 32)
        elif p['second_atomic']:
            effect=effect and any(w['after']==64 and w['atomic']for w in wr)and (both or last==64)
        ctx.note(ctx.rows[-1],location=[key,o],actors=[a['thread'],b['thread']],stores=values,loaded=[x['result']for x in rd],last=last,ordered=ordering,atomics=[a['atomic'],b['atomic']],width=word)
    return dict(location=target,sync=sync,values=effect)

