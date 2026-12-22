from v2trace import *
def evaluate(ctx,p):
    assigned={};boxes=[];roots=[]
    for r,z,k,s in ctx.assigned(r'.'):
        if r['fn']!='main':continue
        if local(z,k)[0]=='i32':
            matched=re.fullmatch(r'copy (_\d+)',s)
            if matched and matched[1]in assigned:assigned[k]=assigned[matched[1]]
            else:
                assigned[k]=[k,r['n'],num(z,k)]
                if num(z,k)==42:roots.append(assigned[k])
        if '::boxed::Box::<i32>::new('not in s:continue
        v=re.search(r'\((?:move |copy )(_\d+)\)',s)
        origin=assigned.get(v[1])if v else None
        key,off,b=lookup(z,ptr(z,k))
        if key is not None:
            boxes.append([r['n'],key,off,z['memory'][key][:2],integer(b,4,True),origin])
    freed=copy=stable=active=False
    if len(boxes)==1:
        n,key,off,mem,val,origin=boxes[0]
        releases=[r['n']for r in ctx.rows for x in r['access'] if x[1:3]==['deallocation',key]]
        active=bool(releases)
        freed=mem==['Machine(Rust)',4]and off==0 and len(releases)==1 and releases[0]>n and len([e for e in ctx.access if e[1:5]==['deallocation',key,0,4]])==1
        content=[integer(r['memory'][key][-1],4,True)for r in ctx.rows if key in r['memory'] and n<r['n']]
        copy=bool(origin)and origin[2]==val==42 and content and all(x==42 for x in content)
        if freed and roots:
            base=origin if origin and origin[2]==42 else roots[0]
            v,start,initial=base
            xs=[r for r in ctx.rows if r['fn']=='main'and r['n']>start and v in r['values']]
            stable=bool(xs) and xs[-1]['n']>=releases[0]and all(local(r,v)[0]=='i32'and num(r,v)==42 and addr(local(r,v)[1])[1]!=key for r in xs)
        ctx.note(ctx.rows[n],object=boxes[0],origin=origin,storage_values=sorted(set(x for x in content if x is not None)),release_steps=releases,stable=stable)
    if ctx.kind=='entry':return dict(box_lifetime=active)
    return dict(owned=freed,copied=bool(copy),ordinary=stable)

