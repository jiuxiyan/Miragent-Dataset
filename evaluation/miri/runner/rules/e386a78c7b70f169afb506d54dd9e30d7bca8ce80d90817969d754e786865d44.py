
from v2trace import *
def evaluate(ctx,p):
    results=[];correct=[]
    for r in ctx.frame('foo'):
        a=ptr(r,'_1')
        key,off,raw=lookup(r,a)
        ret=ctx.ret(r)
        if ret is None or off is None:continue
        value=num(ret,'_0')
        read=any(h[1]=='read' and h[2]==key and h[3]<=off<h[3]+h[4] for z in ctx.rows[r['n']:ret['n']+1] for h in z['access'])
        correct.append((a%4!=0)and off%2==1 and read and local(ret,'_0')[0]=='u8'and value==integer(raw,1))
        results.append(value)
        ctx.note(r,offset=off,read=read,value=value,exit=ret['n'])
    if ctx.kind=='entry':return dict(odd_field=bool(correct) and any(correct))
    intact=[num(r,'_1')for r in ctx.frame('__intact')]
    if p['aligned']:return dict(field_results=results,untouched=intact)
    return dict(adjacent=results,odd_unchanged=intact)
