from v2trace import *
def evaluate(ctx,p):
    ops=[];reads=[];attempt=False
    for r,z,k,s in ctx.assigned(r'^(?:std|core)::ptr::'):
        m=re.search(r'::((?:wrapping_)?(?:byte_)?(?:add|sub|offset)|map_addr|with_addr)(?:::<.*>)?\((?:move |copy )(_\d+), (.+?)\) ->',s)
        if not m or local(z,k)[0] not in ('*const u8','*mut u8'):continue
        op,v,arg=m.groups();a=ptr(r,v);b=ptr(z,k);key=addr(local(r,v)[1])[1]
        if a is None or b is None:continue
        mem=r['memory'].get(key);new=z['memory'].get(key)
        if op in ('map_addr','with_addr'):
            if op=='map_addr':
                args=[t for t in ctx.rows[r['n']+1:z['n']] if t['thread']==r['thread'] and t['depth']>r['depth'] and t['step']=='return' and local(t,'_0')[0]=='usize' and num(t,'_2')==a]
                q=num(args[0],'_0') if len(args)==1 else None
            else:q=opval(r,arg)[1]
            if a==b and a==q:continue
            delta=q-a if q is not None else None
        else:
            delta=opval(r,arg)[1]
            if delta is not None and op.endswith('sub'):delta=-delta
        attempt=True
        ok=bool(mem and mem[2] is not None and new and new[1:3]==mem[1:3] and addr(local(z,k)[1])[1]==key)
        rel=a-mem[2] if ok else None;end=b-mem[2] if ok else None
        within=ok and (0<=rel<=mem[1] and 0<=end<=mem[1])
        correct=bool(within and delta is not None and b==a+delta and end==1 and
            ((rel==0 and delta==1) or (rel==mem[1]==2 and delta==-1)))
        effect=bool(correct and mem[-1][:2]=='16' and new[-1]==mem[-1] and local(z,k)[0]==local(r,v)[0])
        ctx.note(r,operation=op,base=a,delta=delta,obtained=b,owner=key,relative=rel,landing=end,inside=within,stable=effect)
        ops.append((z['n'],key,b,correct,within,effect))
    for r,z,k,s in ctx.assigned(r'(?:^(?:copy|move) \(\*_|::read(?:_unaligned)?(?:::<.+>)?\()'):
        m=re.search(r'(?:\(\*|(?:move |copy ))(_\d+)',s)
        if not m or local(z,k)[0]!=p['type']:continue
        for n,key,q,*_ in ops:
            if r['n']<n or q!=ptr(r,m[1]) or not key or key not in r['memory']:continue
            mem=r['memory'][key]
            hit=any(e[1:5]==['read',key,1,p['width']]for e in z['access'])
            expect=mem[-1][2:4];actual=octets(z,k)
            reads.append(hit and len(expect)==2 and '?'not in expect and expect==actual)
            ctx.note(r,owner=key,read=hit,expected=expect,observed=actual)
    if ctx.kind=='entry':return dict(motion=attempt)
    return dict(stepped=bool(ops)and all(o[3] for o in ops),within=bool(ops)and all(o[4] for o in ops),effect=bool(ops)and all(o[5] for o in ops)and all(reads))
