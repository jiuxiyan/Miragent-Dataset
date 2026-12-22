
from v2trace import *
def evaluate(ctx,p):
    paths=[];recv=[];freed=[]
    for r in ctx.rows:
        m=re.search(r'<dyn (T[12]) as \1>::(method[12])\((?:move |copy )?(_\d+)\)',r['step'])
        if not m:continue
        arg=ptr(r,m[3])
        target=next((z for z in ctx.rows[r['n']+1:] if z['thread']==r['thread']),None)
        if not target:continue
        enter=target['pc']=='bb0[0]' and target['depth']>r['depth'] and target['fn'].endswith(' as '+m[1]+'>::'+m[2])
        actual=ptr(target,'_1')
        exit=ctx.ret(target)
        ok=enter and arg is not None and arg==actual and exit is not None
        paths.append(ok)
        key,offset,buf=lookup(target,actual)
        if target['fn']=='<i32 as T1>::method1' and buf:
            recv.append(integer(buf,4,signed=True))
            freed.append(bool(exit)and any(a[1]=='deallocation'and a[2]==key and a[5]==actual for z in ctx.rows[target['n']:exit['n']+2]for a in z['access']))
        ctx.note(r,callee=target['fn'],receiver_matches=ok,owner=key)
    if ctx.kind=='entry':return dict(dynamic_receiver=bool(paths)and all(paths))
    return dict(delivered=recv,ownership=bool(freed)and all(freed)and all(paths),effects=(ctx.stdout==ctx.stderr==b''))
