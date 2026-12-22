
from v2trace import *
def evaluate(ctx,p):
    if ctx.kind=='entry':
        paths=[]
        for r in ctx.frame(r'safe::split_at_mut::<.*>'):
            result=ctx.ret(r)
            arg=octets(r,'_1')
            mid=num(r,'_2')
            if result is None or not arg or len(arg)!=32 or mid is None:continue
            base,n=struct.unpack('<QQ',bytes.fromhex(arg))
            value=octets(result,'_0')
            if not value or len(value)<64 or '?' in value[:64]:continue
            left,a,right,b=struct.unpack('<QQQQ',bytes.fromhex(value[:64]))
            width=re.search('::<([ui])(8|16|32|64|128)>',r['fn'])
            ok=left==base and a==mid and a+b==n and n>0 and mid<=n
            if width:ok=ok and right==base+mid*(int(width[2])//8)
            ctx.note(r,exit=result['n'],length=n,mid=mid,first=a,second=b,offset=right-left)
            paths.append(ok)
        return dict(split_return=bool(paths) and all(paths))
    rows=[]
    for r in ctx.frame('__sample'):
        vals=[num(r,'_'+str(j))for j in range(1,5)]
        ctx.note(r,values=vals);rows.append(vals)
    if p.get('equal'):
        return dict(ordered_halves=[v[:2]for v in rows],original_updates=[v[2:]for v in rows])
    return dict(empty_edges=rows)
