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
    if ctx.kind!='entry':
        result=client_result(ctx,p)
        result['outcome']=result['outcome'] and len(ctx.frame('spawn_thread'))==2
        return result
    launches=ctx.frame('spawn_thread');finish=ctx.frame('finish')
    workers,born,waits,complete=threads(ctx)
    ops=[x for x in sync_ops(ctx) if 'AtomicPtr' in x['ty']]
    passed=False
    if len(launches)==len(finish)==len(workers)==1:
        start,f=launches[0],finish[0]
        end=ctx.ret(f);created=ctx.ret(start)
        t=next(iter(workers));ad=ptr(f,'_2');key,off,raw=lookup(f,ad)
        joins=[(x['n'],z['n']) for x,z,k,s in ctx.assigned(r'::join\(') if x['fn']=='finish' and workers[t][1]<z['n']]
        spawns=[x['n'] for x,y,k,s in ctx.assigned(r'::spawn(?:::<.*>)?\(') if x['fn']=='spawn_thread']
        puts=[x for x in ops if x['thread']==0 and x['after']==ad and 'write' in x['access'] and x['n']>=f['n']]
        if end and created and key and len(puts)==len(joins)==len(spawns)==1:
            pub=puts[0];join=joins[0][1]
            received=[x for x in ops if x['thread']==t and x['result']==ad and x['key']==pub['key'] and 'read' in x['access'] and x['n']>pub['n']]
            stores=[r['n'] for r in ctx.rows if any(e[:5]==[t,'write',key,off,1] for e in r['access'])]
            reads=[r['n'] for r in ctx.rows[join:end['n']+1] if any(e[:5]==[0,'read',key,off,1] for e in r['access'])]
            cleared=any(x['thread']==0 and 'write' in x['access'] and x['n']<spawns[0] and x['after']==0 and x['key']==pub['key'] for x in ops)
            if received and len(stores)==1 and reads:
                store=stores[0]
                written=integer(lookup(ctx.rows[store],ad)[2],1)
                final=integer(lookup(end,ad)[2],1)
                # Actual initialization and spawn ordering for optimized MIR are also checked by Miri.
                passed=bool(cleared and f['memory'][key][0]=='Stack' and off==0
                            and created['n']<f['n'] and received[-1]['n']<store<=workers[t][1]<join<=reads[0]
                            and written==final and written is not None)
                ctx.note(f,argument=ad,worker=t,storage=key,reset=cleared,publication=pub,loads=received,store=store,
                         observed=written,readback=reads,final=final,join=join)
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
