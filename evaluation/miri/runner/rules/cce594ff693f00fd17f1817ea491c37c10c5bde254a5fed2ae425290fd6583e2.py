from v2trace import *
def evaluate(ctx,p):
    expected='std::num::NonZero<u32>';ptrs=[];calls=[]
    for r,z,k,s in ctx.assigned(r'.'):
        if r['fn']!='main':continue
        if 'ReifyFnPointer'in s and s.startswith('f as '):
            ptrs.append([r['n'],local(z,k)[0],ptr(z,k),addr(local(z,k)[1])[1]])
        m=re.match(r'^(?:move |copy )?(_\d+)\(\) -> ',s)
        direct=s.startswith('f() -> ')
        if not m and not direct:continue
        if not direct and local(r,m[1])[0] not in ('fn() -> '+expected,'fn() -> u32'):continue
        inner=ctx.rows[r['n']+1]
        if inner['n']>=z['n'] or inner['depth']!=r['depth']+1 or inner['pc']!='bb0[0]':continue
        end=ctx.ret(inner)
        if not end or end['n']>=z['n']:continue
        src=local(end,'_0')[0];ret=integer(octets(end,'_0'),4);dest=local(z,k)[0];got=integer(octets(z,k),4)
        address,tag=(None,None) if direct else addr(local(r,m[1])[1])
        bound=any(n<r['n'] and ty=='fn() -> '+expected and a and q and (direct or (a==address and q==tag))for n,ty,a,q in ptrs)
        calls.append([inner['fn']=='f'and bound,src==expected and ret is not None and 0<ret<2**32,dest in (expected,'u32')and got==ret])
        ctx.note(r,called=inner['fn'],dispatch=[address,tag,direct,bound],return_slot=[src,ret],receiver=[dest,got])
    ctx.note(ctx.rows[-1],pointers=ptrs)
    if ctx.kind=='entry':return dict(invoke=bool(calls and ptrs))
    return {name:bool(calls)and all(x[j]for x in calls)for j,name in enumerate(['function','nonzero','same'])}
