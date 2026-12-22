
from v2trace import *
def evaluate(ctx,p):
    results=[];sizes=[];names=[]
    for r,z,k,s in ctx.assigned(r'^(?:std|core)::mem::MaybeUninit::<.*>::(?:uninit|zeroed)\('):
        ty=local(z,k)[0]or''
        if not re.match(r'^(?:std|core)::mem::MaybeUninit<',ty):continue
        key,mem=alloc(z,k)
        observed=mem[1] if mem else None
        activity=[a[1:5]for a in ctx.access if key and a[2]==key and a[1]in ('read','write')and a[4]]
        sizes.append(observed==0 and not activity and mem[-1]=='')
        names.append(ty in ('std::mem::MaybeUninit<!>','core::mem::MaybeUninit<!>'))
        results.append(k);ctx.note(r,type=ty,slot=key,bytes=observed,activity=activity)
    if ctx.kind=='entry':return dict(construct=bool(results))
    return dict(storage=bool(sizes)and all(sizes),uninhabited=bool(names)and all(names))
