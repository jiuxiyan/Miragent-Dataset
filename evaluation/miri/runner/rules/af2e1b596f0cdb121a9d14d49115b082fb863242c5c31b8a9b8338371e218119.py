from v2trace import *
def evaluate(ctx,p):
    abi=p['abi'];expected='extern "C" fn()' if abi else 'fn()'
    owner='main' if ctx.kind=='entry' else '__miragent_original_main'
    pins=[];calls=[];reified=[]
    for r,z,v,s in ctx.assigned(r'.'):
        if r['fn']=='main' and ctx.kind!='entry' and s.startswith('f as ')and local(z,v)[0]==expected:
            pins.append([r['n'],ptr(z,v,z['_word'])])
        if r['fn']!='main' and s.startswith('f as ') and 'ReifyFnPointer'in s and local(z,v)[0]==expected:
            reified.append([r['n'],ptr(z,v,z['_word']),addr(local(z,v)[1])[1]])
        if r['fn']!=owner:continue
        m=re.match(r'^(?:move |copy )?(_\d+)\(\) -> ',s)
        direct=(abi and s.startswith('f() -> '))
        if not direct and not m:continue
        if m and local(r,m[1])[0]!=expected:continue
        nested=ctx.rows[r['n']+1]
        if nested['n']>=z['n']or nested['depth']<=r['depth']or nested['pc']!='bb0[0]':continue
        end=ctx.ret(nested)
        if not end or end['n']>=z['n']:continue
        addr0=None if direct else ptr(r,m[1],r['_word'])
        tag=None if direct else addr(local(r,m[1])[1])[1]
        origin=direct or any(ctx.frame(owner)[0]['n']<=j<r['n']and a==addr0 and q==tag and tag is not None for j,a,q in reified)
        calls.append([r['n'],nested['fn'],addr0,direct,local(end,'_0')[0],local(z,v)[0],end['n'],z['n'],origin])
        ctx.note(r,dispatch=calls[-1],required_type=expected)
    if ctx.kind=='entry':return dict(invoke=bool(calls))
    pinned=bool(len(pins)==1 and pins[0][1] and len(ctx.frame(owner))==1 and pins[0][0]<ctx.frame(owner)[0]['n'])
    target=bool(pinned and calls and all(e[1]=='f' and e[-1]for e in calls))
    returns=bool(calls and all(t==u=='()'and n<end<after for n,_,_,_,t,u,end,after,_ in calls))
    ctx.note(ctx.rows[-1],pointer=pins,origins=reified,transfers=calls)
    return dict(typed=pinned,target=target,returned=returns)

