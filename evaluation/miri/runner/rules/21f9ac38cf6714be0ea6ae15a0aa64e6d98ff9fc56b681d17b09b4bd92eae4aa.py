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
    if ctx.kind!='entry':
        return client_result(ctx,p)
    workers,born,waits,joined_all=threads(ctx)
    revision=p['slots'].get(ctx.slot)
    views=[]
    for r in ctx.frame('convert'):
        z=ctx.ret(r)
        if not z:continue
        a=ptr(r,'_1');b=ptr(z,'_0');obj,o,src=lookup(r,a);dst,t,after=lookup(z,b)
        views.append([r['n'],z['n'],obj,o,dst,t,integer(src,2),integer(after,2)])
    ops=sync_ops(ctx)
    data=[x for x in ops if 'AtomicU' in x['ty'] and x['width'] in (1,2) and ctx.rows[x['n']]['fn']!='convert']
    stores=[x for x in data if x['width']==2 and 'write' in x['access']]
    narrow=[x for x in data if x['width']==1]
    good=False
    if revision and len(views)==len(stores)==len(narrow)==1:
        w,v=stores[0],narrow[0]
        _,ret,key,base,dst,offset,initial,unchanged=views[0]
        byte=1 if revision=='snd' else 0
        linked=bool(key and key==dst==w['key']==v['key'] and base==offset==w['offset'] and v['offset']==base+byte and initial==unchanged and ret<v['n'])
        a,b=sorted([w,v],key=lambda x:x['n'])
        left,right=a['thread'],b['thread']
        ordered=(joined(born,waits,left,right,b['n']) or handshake(ctx,ops,a,b)
                 or (left==0 and right in born and a['end']<born[right][1]))
        if not ordered:
            barrier=[]
            for r,z,k,s in ctx.assigned(r'Barrier.*::wait\('):
                args=argnames(s)
                if args:barrier.append((r['thread'],r['n'],z['n'],ptr(r,args[0])))
            ordered=any(t==left and u==right and ad and ad==other and a['end']<start<stop<b['n']
                        for t,start,_,ad in barrier for u,_,stop,other in barrier)
        if not ordered and a is w:
            ordered=any(x['thread']==right and w['end']<=x['n']<v['n'] and x['width']==2
                        and x['key']==w['key'] and x['offset']==w['offset'] and x['result']==w['after']==1
                        and acquire(x['order']) and release(w['order']) for x in data)
        actors=left!=right and ({left,right}-{0})==set(workers) and joined_all
        state=0;correct=True
        for x in (a,b):
            shift=byte*8 if x is v else 0
            mask=255 if x is v else 65535
            before=(state>>shift)&mask
            correct=correct and x['before']==before and ('read' not in x['access'] or x['result']==before)
            if x is v and not p['writing']:
                correct=correct and 'read' in x['access'] and x['after']==before
            else:
                correct=correct and 'write' in x['access'] and x['after']==1
                state=(state&~(mask<<shift))|(1<<shift)
        final=next((integer(r['memory'][key][-1][base*2:],2) for r in reversed(ctx.rows)
                    if key in r['memory'] and r['n']>=b['end']),None)
        correct=correct and final==state
        good=bool(linked and actors and ordered and correct)
        ctx.note(ctx.rows[-1],revision=revision,view=views,linked=linked,actors=actors,
                 ordered=ordered,accesses=data,final=final,expected=state)
    return dict(operation=good)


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
