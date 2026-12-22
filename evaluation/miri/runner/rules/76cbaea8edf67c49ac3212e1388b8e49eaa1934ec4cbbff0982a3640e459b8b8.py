from v2trace import *
def evaluate(ctx,p):
    actual=ctx.frame(re.escape(p['name']));calls=[];evidence=[]
    for r,z,k,s in ctx.assigned(r'^(?:move |copy )?_\d+\('):
        if r['fn']!='main':continue
        m=re.match(r'^(?:move |copy )?(_\d+)\((?:move |copy )(_\d+)\) -> ',s)
        if not m or not ptr(r,m[1]):continue
        ty=local(r,m[1])[0]or'';arg=local(r,m[2])[0];orig=octets(r,m[2])
        if not ty.startswith('fn('):continue
        calls.append(r['n'])
        inside=[f for f in actual if r['n']<f['n']<z['n']and ctx.ret(f)and ctx.ret(f)['n']<z['n']]
        if len(inside)!=1:continue
        f=inside[0];end=ctx.ret(f);invoked=ctx.rows[r['n']+1]
        adapter=invoked['n']!=f['n']
        index='_2' if '{closure' in invoked['fn']else '_1'
        call=ctx.rows[f['n']-1];q=re.search(r'\((?:move |copy )(_\d+)\) -> ',call['step'])
        received=local(f,'_1')[0];out=local(end,'_0')[0]
        signature=bool(arg in (p['receiver'],p['wrapper'])and ty=='fn('+arg+')'and local(invoked,index)[0]==arg
                       and q and local(call,q[1])[0]==received==p['receiver']and out==local(z,k)[0]=='()')
        got=octets(f,'_1');via=octets(invoked,index)
        equal=bool(got and orig and len(got)==2*p['size']and '?'not in got and orig==via==got and q and octets(call,q[1])==got)
        evidence.append([f['n'],signature,equal])
        ctx.note(r,pointer=ty,parameter=arg,intermediate=[invoked['fn'],adapter,via],callee=[f['fn'],received,got],caller=orig)
    if ctx.kind=='entry':return dict(indirect=bool(calls))
    ok=bool(calls and len(calls)==len(evidence)and [a[0]for a in evidence]==[f['n']for f in actual])
    return dict(frames=ok,types=ok and all(a[1] for a in evidence),values=ok and all(a[2]for a in evidence))
