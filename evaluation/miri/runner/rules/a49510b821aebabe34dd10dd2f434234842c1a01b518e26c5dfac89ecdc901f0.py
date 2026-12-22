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
    frames=[r for r in ctx.calls if r['fn']=='race' and r['thread']==0 and local(r,'_1')[0]=='i32']
    values=[];valid=[];ordered=[];active=[];actual=[]
    for r in frames:
        z=ctx.ret(r)
        if not z:continue
        a=num(r,'_1');values.append(a)
        tids=[t for t,(lo,hi) in workers.items()if r['n']<=lo<hi<=z['n']]
        key=addr(local(z,'_1')[1])[1] if local(z,'_1')[1].startswith('Left(')else None
        loads=[]
        for x,y,k,s in ctx.assigned(r'^(?:copy|move) \(\*_|::read|::clone'):
            tid=x['thread']
            if tid not in tids or local(y,k)[0]!='i32':continue
            m=re.search(r'(?:\(\*|(?:move |copy ))(_\d+)',s)
            if not m:continue
            address=ptr(x,m[1]);obj,o,b=lookup(x,address)
            if not obj or not any(e[:5]==[tid,'read',obj,o,4]for e in y['access']):continue
            loads.append([x['n'],obj,o,num(y,k),integer(b,4,True)])
        active.append(len(tids)==len(loads)==1)
        valid.append(bool(key and loads)and all(k==key and o==0 for n,k,o,v,u in loads))
        actual.append(bool(loads)and all(v==u==a for n,k,o,v,u in loads))
        dead=[x['n']for x in ctx.rows if key and any(e[:3]==[0,'deallocation',key]for e in x['access'])]
        ordered.append(bool(len(tids)==len(dead)==1 and joined(born,waits,tids[0],0,z['n'])and z['n']<dead[0]))
        ctx.note(r,argument=a,storage=key,workers=tids,reads=loads,retired=dead,returned=z['n'])
    observed=bool(frames)and len(frames)==len(active)and all(active)
    if ctx.kind=='entry':return dict(launched=observed)
    return dict(origin=observed and all(valid),range_read=values==p['values']and all(actual),release=done and observed and all(ordered))

