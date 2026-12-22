
from v2trace import *
def evaluate(ctx,p):
    found=[];values=[];effects=[]
    for r,z,k,s in ctx.assigned(r'^(?:core|std)::ptr::drop_in_place::'):
        arg=re.search(r'\((?:move |copy )(_\d+)\)',s)
        if not arg:continue
        q=ptr(r,arg[1]);obj,o,b=lookup(r,q)
        if not obj:continue
        after=z['memory'].get(obj)
        if not after:continue
        found.append(True)
        before=r['memory'][obj][-1]
        values.append(integer(b,1)==0 and o==0)
        effect=before==after[-1]and not any(a[1] in('deallocation','write')and a[2]==obj for y in ctx.rows[r['n']+1:z['n']+1]for a in y['access'])
        effects.append(effect)
        ctx.note(r,object=obj,offset=o,typ=local(r,arg[1])[0],before=before,after=after[-1],unchanged=effect)
    if ctx.kind=='entry':return dict(dropped=bool(found))
    return dict(location=bool(values)and all(values),no_change=bool(effects)and all(effects))
