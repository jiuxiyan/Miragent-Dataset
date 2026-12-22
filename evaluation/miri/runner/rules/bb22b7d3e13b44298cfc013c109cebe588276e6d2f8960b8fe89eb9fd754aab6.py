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
    workers,born,waits,complete=threads(ctx);ops=sync_ops(ctx);w=ctx.rows[0]['_word']
    links=[]
    for pub in ops:
        if 'AtomicPtr<usize>'not in pub['ty'] or 'write'not in pub['access']or pub['before']!=0 or not pub['after']:continue
        owner=pub['thread'];base=pub['after'];r=ctx.rows[pub['end']];key,off,content=lookup(r,base)
        if owner not in workers or not key or off!=0 or r['memory'][key][:2]!=['Stack',w]:continue
        prior=[a for rr in ctx.rows[:pub['n']+1]for a in rr['access'] if a[1:5]==['write',key,0,w]]
        got=[x for x in ops if x['n']>pub['n'] and x['thread'] in workers and x['thread']!=owner and x['key']==pub['key']and x['offset']==pub['offset']and x['result']==base and 'read'in x['access']]
        if not got:continue
        acquire_pointer=got[0];other=acquire_pointer['thread']
        writes=[];reads=[];end=[]
        for row in ctx.rows[pub['end']:]:
            for who,access,k,offset,width,*rest in row['access']:
                if (k,offset,width)!=(key,0,w):continue
                if access=='deallocation':end.append([row['n'],who]);continue
                value=integer(row['memory'][key][-1],w)if key in row['memory']else None
                if access=='write':writes.append([row['n'],who,value])
                elif access=='read':reads.append([row['n'],who,value])
        if len(writes)<2:continue
        consumer=next((x for x in writes if x[1]==other),None)
        restore=next((x for x in writes if x[1]==owner),None)
        if not consumer or not restore:continue
        access=[]
        for q in ctx.rows[acquire_pointer['end']:consumer[0]]:
            z=ctx.after(q)
            if q['thread']!=other or not z or z['n']!=consumer[0]:continue
            m=re.search(r'^\(\*(_\d+)\) = |::write(?:::<[^>]*>)?\((?:move |copy )(_\d+)',q['step'])
            if m:
                v=m[1]or m[2]
                if ptr(q,v,w)==base and lookup(q,base)[0]==key and local(q,v)[0]=='*mut usize':
                    access.append(q['n'])
        slot=bool(len(workers)==2 and prior and prior[0][0]==owner and integer(content,w)==0 and access and writes==[consumer,restore])
        handoff=release(pub['order'])and acquire(acquire_pointer['order'])
        ack=[]
        for x in ops:
            if x['thread']!=other or x['n']<consumer[0]or 'write'not in x['access']or not release(x['order']):continue
            for y in ops:
                if y['thread']!=owner or not x['n']<y['n']<restore[0] or 'read'not in y['access']or not acquire(y['order']):continue
                if x['key']==y['key']and x['offset']==y['offset']and x['after']==y['result'] and not any(x['n']<v['n']<y['n'] and v['key']==x['key']and v['offset']==x['offset']and 'write' in v['access']for v in ops):
                    ack.append([x['n'],y['n']])
        join=joined(born,waits,other,owner,restore[0])
        ordered=bool(complete and handoff and (join or ack) and consumer[0]<restore[0] and len(end)==1 and end[0][1]==owner and end[0][0]>restore[0])
        final=bool(restore[2]==1 and end and any(restore[0]<n<end[0][0]and t==owner and v==1 for n,t,v in reads))
        links.append([slot,ordered,consumer[2]==3,final])
        ctx.note(r,object=key,initial=integer(content,w),publish=pub,received=acquire_pointer,writes=writes,reads=reads,end=end,store=access,join=join,ack=ack)
    if ctx.kind=='entry':return dict(write=bool(links))
    return {k:len(links)==1 and links[0][j] for j,k in enumerate(['same','ordering','first','final'])}
