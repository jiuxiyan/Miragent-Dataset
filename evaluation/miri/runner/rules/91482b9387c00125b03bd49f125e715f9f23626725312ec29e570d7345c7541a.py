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
    one=ctx.frame('thread_1');two=ctx.frame('thread_2')
    if ctx.kind!='entry':
        result=client_result(ctx,p)
        result['outcome']=result['outcome'] and len(one)==len(two)==2 and all(read_positions(ctx,r) for r in one)
        return result
    workers,born,waits,done=threads(ctx)
    passed=False
    if len(one)==len(two)==1:
        u,v=one[0],two[0];r=ctx.ret(u);z=ctx.ret(v)
        a=ptr(u,'_1');b=ptr(v,'_1')
        key,o,src=lookup(u,a);obj,off,dst=lookup(v,b)
        accesses=read_positions(ctx,u)
        if r and z and key and obj:
            updated=[q['n'] for q in ctx.rows[v['n']+1:z['n']+1]
                     if any(e[:5]==[v['thread'],'write',obj,off,1] for e in q['access'])]
            left,right=sorted([u,v],key=lambda x:x['n'])
            start=left['thread'];finish=right['thread']
            ordered=joined(born,waits,start,finish,right['n']) or handshake(ctx,sync_ops(ctx),
                        dict(thread=start,end=ctx.ret(left)['n']),dict(thread=finish,n=right['n']))
            same=bool(a==b and key==obj and off==o and accesses and updated
                      and all(t[1:4]==[a,key,o] for t in accesses))
            initial=integer(lookup(left,a)[2],1)
            visible=integer(lookup(z,b)[2],1)
            last=next((integer(q['memory'][key][-1][2*o:],1) for q in reversed(ctx.rows)
                       if key in q['memory'] and q['n']>=z['n']),None)
            live=all(not any(e[1:3]==['deallocation',key] for e in q['access'])
                     for q in ctx.rows[left['n']:ctx.ret(right)['n']+1])
            passed=bool(done and same and live and ordered and initial==0 and visible==last
                        and visible is not None and len(workers)==2 and {start,finish}==set(workers))
            ctx.note(left,read=accesses,write=updated,read_storage=[key,o],write_storage=[obj,off],lifetime=live,
                     first=start,second=finish,ordered=ordered,initial=initial,visible=visible,last=last)
    return dict(operation=passed)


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
