from v2trace import *
def evaluate(ctx,p):
    sequences=[];entry='main' if ctx.kind=='entry'else'__miragent_original_main'
    for r,z,k,s in ctx.assigned(r'^f\('):
        if r['fn']not in ('main',entry):continue
        middle=ctx.rows[r['n']+1:z['n']]
        if not middle or middle[0]['fn']!='f' or middle[0]['pc']!='bb0[0]':continue
        source=middle[0];value=num(source,'_1')
        tails=[a for a in middle if a['fn']=='f'and a['step'].startswith('tailcall ')]
        last=[a for a in middle if a['pc']=='bb0[0]' and a['fn']=='g']
        if len(tails)!=1 or len(last)!=1:continue
        t=tails[0];target=ctx.rows[t['n']+1];out=last[0];end=ctx.ret(out)
        if not (target['pc']=='bb0[0]' and t['n']<target['n']<out['n'] and end and end['n']<z['n']):continue
        m=re.search(r'\(([^()]+)\)$',t['step']);n=re.match(r'tailcall (?:move |copy )(_\d+)\(',t['step'])
        ty,arg=opval(t,m[1]) if m else (None,None)
        recv='_2' if '{closure' in target['fn']else '_1'
        passed=num(target,recv);got=num(out,'_1')
        valid=bool((not n or local(t,n[1])[0]=='fn(u32)') and ty==local(source,'_1')[0]==local(target,recv)[0]=='u32' and local(out,'_1')[0]=='i32' and local(end,'_0')[0]=='()' and not any('(Transmute)'in a['step']and 'fn('in a['step']for a in middle))
        same=bool(value is not None and value==arg==passed==got and 0<=value<=2147483647)
        sequences.append([r['fn'],value,valid,same])
        ctx.note(r,entered=[source['n'],value],tail=[t['n'],ty,arg],wrapper=[target['fn'],target['n'],passed],terminal=[out['n'],got],complete=end['n'])
    own=[a for a in sequences if a[0]==entry]
    if ctx.kind=='entry':return dict(tail=bool(own))
    supplied=[a[1]for a in sequences if a[0]=='main']
    return dict(domain=bool(own and supplied==p['values'] and len(sequences)==len(ctx.frame('f'))),signature=bool(sequences)and all(x[2]for x in sequences),delivery=bool(sequences)and all(x[3]for x in sequences))
