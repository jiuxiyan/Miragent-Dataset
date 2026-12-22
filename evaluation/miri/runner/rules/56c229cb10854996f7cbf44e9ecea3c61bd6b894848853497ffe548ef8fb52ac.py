
from v2trace import *
def evaluate(ctx,p):
    produced=[];items={};consistent=[];valid=[]
    for r,a,k,s in ctx.assigned('.*'):
        t=local(a,k)[0]or''
        if 'fn('not in t:continue
        value=ptr(a,k)
        if not value:continue
        coerce=re.search(r'PointerCoercion\((?:ReifyFnPointer|ClosureFnPointer)',s)
        if coerce:
            items.setdefault(value,set()).add(t)
            ctx.note(r,source_type=t,address=value,item=s.split(' as ')[0])
        if t=='fn()':
            produced.append(value)
            ok=items.get(value,set())=={'fn()'}
            valid.append(ok)
            if 'Transmute'in s:
                m=re.match(r'(?:move |copy )?(_\d+) as ',s)
                consistent.append(bool(m)and ptr(r,m[1])==value and ok)
            ctx.note(r,destination=t,address=value,matching_origin=ok)
    if ctx.kind=='entry':return dict(constructed=bool(produced))
    return dict(origin=bool(valid)and all(valid),roundtrip=bool(valid)and all(consistent))
