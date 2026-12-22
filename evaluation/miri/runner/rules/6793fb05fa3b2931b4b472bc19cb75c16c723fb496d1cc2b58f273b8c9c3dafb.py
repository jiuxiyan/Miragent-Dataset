from v2trace import *
def evaluate(ctx,p):
    cas=p['compare'];ops=[];w=4
    for r,z,k,s in ctx.assigned(r'AtomicI32::(?:compare_exchange(?:_weak)?|load)\('):
        if r['thread']!=0 or cas!=('compare_exchange' in s):continue
        m=re.search(r'AtomicI32::(\w+)\((.+)\) ->',s)
        if not m:continue
        args=m[2].split(', ');args=[re.sub(r'^(copy|move) ','',v)for v in args]
        if len(args)!=(5 if cas else 2):continue
        v=args[0];base=ptr(r,v);key,o,b=lookup(z,base)
        if not key or not (local(r,v)[0]or'').endswith('::AtomicI32'):continue
        access=[e[1]for e in z['access']if e[2:5]==[key,o,w]and e[0]==r['thread']]
        if 'read'not in access:continue
        mem=r['memory'].get(key)
        orders=[num(r,a)for a in (args[3:]if cas else args[1:])]
        params=[opval(r,a)[1] for a in args[1:3]] if cas else []
        # Pinned compiler and target: discriminant of Result<i32,i32> followed by the four-byte payload.
        buf=octets(z,k)or''
        tag=integer(buf,w)if cas else None
        val=integer(buf[2*w:],w,True) if cas else num(z,k)
        start=integer(mem[-1][2*o:],w,True) if mem else val if 'write' not in access else None
        final=integer(b,w,True)
        later=[x['memory'][key]for x in ctx.rows[z['n']:] if key in x['memory']]
        stable=bool(later)and all(integer(x[-1][2*o:],w,True)==0 for x in later)
        order=orders==([0,0] if cas else [2]) and (params==[1,2]if cas else True)
        state=start==0 and final==0 and stable and access.count('read')==1 and 'write'not in access
        result=val==0 and (tag==1 and local(z,k)[0].endswith('Result<i32, i32>') if cas else local(z,k)[0]=='i32')
        ops.append((order,state,result))
        ctx.note(r,method=m[1],receiver=[key,o],parameters=params,orders=orders,access=access,before=start,after=final,tag=tag,observed=val,stable=stable)
    if ctx.kind=='entry':return dict(operation=bool(ops))
    return dict(arguments=len(ops)==1 and ops[0][0],storage=len(ops)==1 and ops[0][1],outcome=len(ops)==1 and ops[0][2])
