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
    for r,z,k,s in ctx.assigned(r'Atomic(?:Ptr|Bool|Usize|Isize|U\d+|I\d+).*::(?:store|swap|load|fetch_add|fetch_and|fetch_update|compare_exchange(?:_weak)?)(?:::<.*>)?\('):
        t=r['thread'];m=re.search(r'::(load|store|swap|fetch_add|fetch_and|fetch_update|compare_exchange(?:_weak)?)(?:::<.*>)?\(',s);args=argnames(s)
        if not m or len(args)<2:continue
        op=m[1];ty=local(r,args[0])[0]or''
        if '::atomic::Atomic'not in ty:continue
        a=ptr(r,args[0]);key,o,b=lookup(z,a)
        if not key:continue
        access=[e for y in ctx.rows[r['n']+1:z['n']+1]for e in y['access']]
        events=[e[1]for e in access  if e[0]==t and e[2:4]==[key,o]]
        width=next((e[4]for e in access if e[0]==t and e[2:4]==[key,o]and e[1]in ('read','write')),None)
        if not width:continue
        old=lookup(r,a)[2];before=integer(old,width);after=integer(b,width)
        order=num(r,args[-2] if 'compare_exchange'in op and 'write'in events else args[-1])
        if op=='fetch_update':order=num(r,args[1])
        returned=octets(z,k)or''
        if 'compare_exchange'in op or op=='fetch_update':returned=returned[-width*2:]
        loaded=integer(returned,width) if op!='store' else None
        desired=None
        if 'compare_exchange' in op:
            a2=s.split('(',1)[1].split(',')[2].strip()
            v=re.fullmatch(r'const (\d+)_usize',a2)
            if v:desired=int(v[1])
            elif argnames(a2):desired=num(r,argnames(a2)[0])
        ops.append(dict(target=desired,n=r['n'],end=z['n'],thread=t,kind=op,ty=ty,key=key,offset=o,width=width,access=events,order=order,before=before,after=after,result=loaded))
    return ops
def release(o):return o in (1,3,4)
def acquire(o):return o in (2,3,4)


def evaluate(ctx,p):
    workers,born,waits,done=threads(ctx);relay=p['relay'];trigger=p['signal']
    ops=[x for x in sync_ops(ctx) if 'AtomicUsize'in x['ty']and x['width']==ctx.rows[0]['_word']]
    writes=[];reads=[];fences=[];returns={}
    for r in ctx.rows:
        t=r['thread'];z=ctx.after(r);s=r['step']
        if not t:continue
        if s=='return'and local(r,'_0')[0]=='u32':returns[t]=num(r,'_0')
        if not z:continue
        if '::fence('in s and argnames(s):fences.append([r['n'],t,num(r,argnames(s)[0])])
        m=re.match(r'(_\d+) = (.*)',s);rhs=m[2]if m else s
        w=re.search(r'^\(\*(_\d+)\) = |::write(?:::<.*>)?\((?:move|copy) (_\d+)',rhs)
        l=re.search(r'^(?:copy|move) \(\*(_\d+)\)|::(?:read|copied)(?:::<.*>)?\((?:move|copy) (_\d+)',rhs)
        x=w or l
        if not x:continue
        v=x[1]or x[2]
        if not (local(r,v)[0]or'').endswith(('u32','Option<&u32>')):continue
        a=ptr(r,v);key,o,b=lookup(r,a)
        if not key or not any(e[:5]==[t,'write'if w else'read',key,o,4]for e in z['access']):continue
        if w:writes.append([r['n'],t,key,o,integer(b,4),integer(lookup(z,a)[2],4)])
        elif m:
            data=octets(z,m[1])or''
            val=integer(data[8:],4) if '::copied('in s and integer(data,4)==1 else num(z,m[1])
            reads.append([r['n'],t,key,o,integer(b,4),val])
    active=chain=ordered=state=False
    def put(x):return 'write'in x['access']
    def rmw(x):return put(x)and 'read'in x['access']and x['result']==x['before']
    if len(writes)==1 and len(workers)==p['count']:
        wn,writer,key,off,old,value=writes[0]
        first=next((x for x in ops if x['thread']==writer and put(x)and x['n']>wn and x['after']==1),None)
        if first:
            site=first['key'],first['offset'];seq=[x for x in ops if (x['key'],x['offset'])==site]
            reset=any(not x['thread']and x['n']<wn and x['after']==0 and (put(x) or x['target']==0) for x in seq)
            middles=[x for x in seq if x['thread'] and x['after']==2 and put(x) and (x['thread']==writer if trigger==2 else x['thread']!=writer)]
            if relay and not middles:
                middles=[x for x in seq if x['thread'] and x['thread']!=writer and not put(x)and 'read'in x['access']and (x['target']==2 or x['kind']=='fetch_update') and (x['result']!=1 or x['kind']=='compare_exchange_weak')]
            if middles:
                mid=middles[0];publisher=mid['thread'] if relay else writer
                participants={writer,mid['thread']}
                end=next((x for x in seq if x['thread']==publisher and put(x)and x['n']>first['n']and x['after']==trigger),None)
                observations=[x for x in seq if x['thread'] and x['thread']not in participants and 'read'in x['access']]
                if observations:
                    see=observations[-1];who=see['thread'];sig=see['result']
                    branch=sig==trigger and (see['kind']!='compare_exchange_weak'or put(see))
                    active=bool(len(participants)==p['count']-1 and (not branch or any(r[1]==who for r in reads)))
                    waited=joined(born,waits,writer,who,see['n'])
                    same=bool(end)and (not relay or (rmw(mid)and mid['result']==1 and first['n']<mid['n']<end['n']))
                    missed=any(x['thread']==publisher and x['n']>first['n'] and x['target']==trigger and not put(x) for x in seq)
                    no_signal=not end and not branch and (missed or (relay and (not put(mid) or mid['result']!=1)))
                    chain=done and (reset or waited)and (same or no_signal)and sig in range(trigger+1)
                    if trigger==2:chain=chain and mid['n']>first['n'] and acquire(see['order'])
                    if not relay:chain=chain and release(first['order'])
                    when=next((r[0]for r in reads if r[1]==who),None)
                    if branch and same and when is not None:
                        released=release(end['order']) or (trigger==2 and rmw(end)and end['result']==1 and release(first['order']))
                        released=released or any(wn<n<end['n'] and u==publisher and release(o) for n,u,o in fences)
                        acquired=acquire(see['order'])or any(see['n']<n<when and u==who and acquire(o)for n,u,o in fences)
                        passed=not relay or (release(first['order'])and acquire(mid['order']))
                        ordered=end['n']<see['n']<when and (waited or(released and acquired and passed))
                    elif not branch:ordered=not reads and returns.get(who)==0
                    payload=[r for r in reads if r[1]==who and r[2:4]==[key,off]]
                    state=old==0 and value==1 and (len(payload)==len(reads)==1 and payload[0][4:]==[1,1] and returns.get(who)==1 if branch else not reads and returns.get(who)==0)
                    ctx.note(ctx.rows[-1],data_write=writes[0],data_reads=reads,first=first,middle=mid,terminal=end,observed=see,branch=branch,waited=waited,fences=fences,reset=reset)
    if ctx.kind=='entry':return dict(participation=active)
    return dict(sequence=chain,ordered=ordered,data=state)

