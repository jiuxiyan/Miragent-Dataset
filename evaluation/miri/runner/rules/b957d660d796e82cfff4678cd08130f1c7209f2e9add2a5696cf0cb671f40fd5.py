from v2trace import *
def locate(r,a,b):
    return {k:m for k,m in r['memory'].items() if m[2] is not None and m[2]<=min(a,b) and max(a,b)<=m[2]+m[1]}
def value(z,k):
    t=local(z,k)[0]or'';s=octets(z,k)
    if not s:return None
    if t in ('usize','isize'):return num(z,k)
    if t in ('(usize, bool)','(isize, bool)')and integer(s[16:],1)==0:return integer(s,8,'isize'in t)
    if t.endswith(('Option<usize>','Option<isize>'))and integer(s,1)==1:return integer(s[16:],8,'isize'in t)
def evaluate(ctx,p):
    converted={};maths={};ops=[];reads=[];allocs=set()
    for r,z,k,s in ctx.assigned('.*'):
        ty=local(z,k)[0]or''
        if '::into_raw('in s and 'Box' in s and ty.startswith('*'):
            key=addr(local(z,k)[1])[1]
            if key:allocs.add(key)
        if 'PointerExposeProvenance' in s or re.search(r'::(?:addr|expose_provenance)\(',s):
            match=re.search(r'(?:move |copy )(_\d+)',s)
            if match and (local(r,match[1])[0]or'').startswith('*')and num(z,k)==ptr(r,match[1]):
                a=num(z,k);converted[a]=r
                ctx.note(r,exposed=a)
        if re.search(r'^(?:Add|Sub)(?:WithOverflow)?\(|::(?:checked|saturating|wrapping)_(?:add|sub)\(',s):
            m=re.search(r'\(([^(),]+), ([^(),]+)\)',s)
            if m:
                x=opval(r,m[1])[1];n=opval(r,m[2])[1]
                if x in converted and n is not None:
                    if 'sub' in s.lower():n=-n
                    q=value(z,k)
                    if q is not None and q==x+n:maths[q]=(x,n,converted[x])
        if not ty.startswith('*'):continue
        typed=re.search(r'::((?:wrapping_)?(?:byte_)?(?:add|sub|offset)|with_addr|map_addr)(?:::<.*>)?\((?:move |copy )(_\d+), (.+?)\) ->',s)
        result=ptr(z,k)
        if result is None:continue
        if typed and s.startswith(('std::ptr::','core::ptr::')):
            op,var,arg=typed.groups();base=ptr(r,var)
            if base is None:continue
            n=opval(r,arg)[1]
            if op=='with_addr':
                if n not in maths:continue
                n=maths[n][1]
            if op=='map_addr':
                records=[]
                for h,a,l,w in ctx.assigned('^(?:Add|Sub)(?:WithOverflow)?\\('):
                    if not r['n']<h['n']<z['n']:continue
                    v=re.search(r'\(([^(),]+), ([^(),]+)\)',w)
                    if not v:continue
                    if opval(h,v[1])[1]!=base:continue
                    n0=opval(h,v[2])[1]
                    if n0 is not None:records.append(-n0 if w.startswith('Sub')else n0)
                n=next((u for u in records if base+u==result),None)
            if n is None:continue
            if op.endswith('sub'):n=-n
            step=1 if 'byte_'in op or 'addr'in op else p['width']
            src=r
        elif ('PointerWithExposedProvenance' in s or '::with_exposed_provenance' in s)and result in maths:
            base,n,src=maths[result];step=1
        else:continue
        members=locate(src,base,result)
        rk=addr(local(z,k)[1])[1]
        candidates=[key for key in members if not rk or rk==key]
        owner=next(iter(candidates),None)
        if not owner and members and ('PointerWithExposedProvenance'in s or '::with_exposed_provenance'in s):owner=next(iter(members))
        correct=(base+n*step==result)
        ops.append((r['n'],owner,base,result,correct))
        ctx.note(r,operation=s,base=base,units=n,stride=step,obtained=result,object=owner,expected=base+n*step)
    if ctx.kind=='entry':return dict(motion=bool(ops))
    owner=bool(ops)and all(o for _,o,_,_,_ in ops)
    effects=bool(ops)
    if p['owned']:
        owners={key for _,key,_,_,_ in ops}
        owner=owner and owners<=allocs
        effects=effects and all(sum(a[1]=='deallocation'and a[2]==key for a in ctx.access)==1 for key in owners)
    for r,z,k,s in ctx.assigned(r'(?:^copy \(\*_|::read(?:_unaligned)?(?:::<.+>)?\()'):
        m=re.search(r'(?:\(\*|(?:move |copy ))(_\d+)',s)
        if not m:continue
        q=ptr(r,m[1])
        for n,key,a,result,ok in ops:
            if n>=r['n']or q!=result or not key or key not in r['memory']:continue
            origin=r['memory'][key];start=q-origin[2]
            event=next((e for e in z['access']if e[1:4]==['read',key,start]),None)
            if event and local(z,k)[0]==p['type']:
                expect=origin[-1][2*start:2*(start+event[4])]
                after=octets(z,k)
                effects=effects and bool(after) and after[:event[4]*2]==expect
                ctx.note(r,read=event[2:5],expected=expect,observed=after)
    return dict(owner=owner,position=bool(ops)and all(e[-1] for e in ops),effects=effects)
