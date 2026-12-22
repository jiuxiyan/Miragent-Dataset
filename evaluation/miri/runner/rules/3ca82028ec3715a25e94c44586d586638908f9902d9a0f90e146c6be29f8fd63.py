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
    workers,born,waits,complete=threads(ctx);ops=sync_ops(ctx);pin=[];results=[]
    owner='main' if ctx.kind=='entry'else'__miragent_original_main'
    for r,z,k,s in ctx.assigned(r'::black_box'):
        if r['fn']=='main' and 'AtomicUsize'in (local(z,k)[0]or''):
            pin.append(addr(local(z,k)[1])[1])
    for root in ctx.frame(owner):
        ret=ctx.ret(root)
        if not ret:continue
        a,b=root['n'],ret['n']
        ids={t for t in born if born[t][0]==0 and a<=born[t][1]<b}
        group=[x for x in ops if a<=x['n']<b and 'AtomicUsize'in x['ty']]
        def ordinary(who,op):
            out=[]
            for r in ctx.rows[a:b]:
                z=ctx.after(r)
                if r['thread']!=who or not z:continue
                m=re.search(r'^\(\*(_\d+)\) = |::write(?:::<[^>]*>)?\((?:copy|move) (_\d+)',r['step']) if op=='write' else re.search(r'= copy \(\*(_\d+)\)|::read(?:::<[^>]*>)?\((?:copy|move) (_\d+)',r['step'])
                if not m:continue
                v=m[1]or m[2];addr0=ptr(r,v);k,o,data=lookup(r,addr0)
                if not k or r['memory'][k][0]!='Stack' or local(r,v)[0]not in ('*mut u32','*const u32'):continue
                if not any(e[:5]==[who,op,k,o,4]for e in z['access']):continue
                if op=='read':
                    n=re.match(r'(_\d+) = ',r['step'])
                    if not n:continue
                    value=num(z,n[1])
                else:value=integer(lookup(z,addr0)[2],4)
                out.append([r['n'],k,o,integer(data,4),value])
            return out
        def pick(access,val):
            return [e for e in group if e['thread']in ids and access in e['access'] and e['after'if access=='write'else'result']==val]
        links=[]
        for put in pick('write',1):
            for take in pick('read',1):
                for send in pick('write',2):
                    for recv in pick('read',2):
                        x,y,t=put['thread'],take['thread'],recv['thread']
                        if len(ids)!=3 or {x,y,t}!=ids or send['thread']!=y or not put['n']<take['n']<=send['n']<recv['n']:continue
                        # A release swap reads the unchanged signal too. A preceding
                        # acquire is the receive edge, not this second read.
                        if take is send and not acquire(take['order']) and any(
                            v['thread']==y and v['key']==take['key'] and v['offset']==take['offset']
                            and put['n']<v['n']<take['n'] and acquire(v['order']) for v in pick('read',1)):continue
                        key=put['key']
                        if not all(e['key']==key and e['offset']==put['offset']for e in [take,send,recv]):continue
                        store=ordinary(x,'write');read=ordinary(t,'read')
                        if not (len(store)==len(read)==1 and store[0][0]<put['n']and recv['n']<read[0][0]):continue
                        links.append([put,take,send,recv,store[0],read[0]])
        if len(links)!=1:continue
        put,take,send,recv,store,read=links[0];key=put['key']
        before=[e for e in group if e['thread']==0 and e['key']==key and e['n']<min(born[t][1]for t in ids)]
        init=bool(put['before']==0 and ((before and before[-1]['after']==0) or a==ctx.frame(owner)[0]['n']))
        valid=bool(init and complete and pin and all(k==key for k in pin) and ctx.rows[put['end']]['memory'][key][0]=='Machine(Global)')
        def transferred(x,y):
            return bool((release(x['order'])and acquire(y['order']))or joined(born,waits,x['thread'],y['thread'],y['n']))
        ordered=bool(transferred(put,take)and transferred(send,recv)and all(any(j==t and until<b for j,_,until in waits)for t in ids))
        same=bool(store[1:3]==read[1:3] and store[3]==0 and store[4]==read[3]==read[4]==1)
        results.append([valid,ordered,same])
        ctx.note(root,pin=pin,initial=before,stages=[put,take,send,recv],written=store,loaded=read,ordered=ordered)
    if ctx.kind=='entry':return dict(chain=len(results)==1)
    return {k:len(results)==2 and all(x[j] for x in results)for j,k in enumerate(['signal','order','data'])}
