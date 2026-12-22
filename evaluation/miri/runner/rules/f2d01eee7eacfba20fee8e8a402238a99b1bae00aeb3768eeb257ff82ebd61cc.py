from v2trace import *
def evaluate(ctx,p):
    n=p['bytes'];fn=p['helper']
    valid=bool(ctx.frame(fn))and bool(ctx.frame('main'))
    starts={};writes={};loads={};immediate={};last={};order=[];direct=False
    for r in ctx.rows:
        if r['fn']!=fn:continue
        s=r['step'];z=ctx.after(r)
        for key,m in r['memory'].items():
            if m[1]==n and '?'not in m[-1]:
                starts.setdefault(key,m[-1]);last[key]=m[-1]
        if not z:continue
        swap=re.search(r'::(?:typed_swap_nonoverlapping|swap|swap_nonoverlapping|swap_with_slice)(?:::<.*>)?\(',s)
        load=re.search(r'::read(?:_unaligned)?(?:::<.*>)?\(|= (?:move |copy )?\(\*_\d+\)',s)
        st=re.search(r'::write(?:_unaligned)?(?:::<.*>)?\(|^\(\*_\d+\) = ',s)
        if not(st or load or swap):continue
        direct=direct or bool(swap)
        for a in z['access']:
            key=a[2]
            if key not in starts or key not in z['memory']:continue
            if a[1]=='read'and (load or swap):
                loads.setdefault(key,set()).update(range(a[3],a[3]+a[4]))
            if a[1]=='write'and (st or swap):
                if key not in order:order.append(key)
                writes.setdefault(key,set()).update(range(a[3],a[3]+a[4]))
                if len(writes[key])==n:immediate.setdefault(key,z['memory'][key][-1])
        if swap or st:ctx.note(r,operation=s,accesses=[a[1:5]for a in z['access'] if a[2]in starts])
    route=valid and bool(order)and bool(loads)
    if len(order)==1 and p['alias']and direct:order=order*2
    exchange=bool(len(order)==2)
    coverage=exchange and all(writes.get(k)==loads.get(k)==set(range(n))for k in order)
    swapped=exchange and all(immediate.get(k)==starts[other]for k,other in zip(order,reversed(order)))
    final=exchange and all(last.get(k)==starts[other]for k,other in zip(order,reversed(order)))
    ctx.note(ctx.rows[-1],targets=order,pre=[starts[k]for k in order],written=[immediate.get(k)for k in order],end=[last.get(k)for k in order])
    if ctx.kind=='entry':return dict(reached=route,transfer=bool(coverage and swapped))
    return dict(extents=bool(coverage),permutation=bool(swapped and final))
