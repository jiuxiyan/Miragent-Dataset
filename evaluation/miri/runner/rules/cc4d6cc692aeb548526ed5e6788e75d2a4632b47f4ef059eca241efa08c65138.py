from v2trace import *
def locate(r,a,b):
    return {k:m for k,m in r['memory'].items() if m[2] is not None and m[2]<=min(a,b) and max(a,b)<=m[2]+m[1]}
def value(z,k):
    t=local(z,k)[0]or'';s=octets(z,k)
    if not s:return None
    if t in ('usize','isize'):return num(z,k)
    if t in ('(usize, bool)','(isize, bool)')and integer(s[16:],1)==0:return integer(s,8,'isize'in t)
    if t.endswith(('Option<usize>','Option<isize>'))and integer(s,1)==1:return integer(s[16:],8,'isize'in t)

def wildcard_origin(ctx,r,var,base,result,output,p):
    # Resolve the cast using the reaching definition of the actual MIR operand.
    # This path requires a concrete provenance exposure and a fresh matching memory event.
    def definition(at,name):
        for a in reversed(ctx.rows[:at['n']]):
            if (a['fn'],a['thread'],a['depth'])!=(at['fn'],at['thread'],at['depth']):continue
            if a['step'] in ('StorageDead('+name+')','StorageLive('+name+')','return'):return None
            if a['step'].startswith(name+' = '):return a
    def source(at,name):
        a=definition(at,name)
        while a:
            m=re.fullmatch(r'_\d+ = (?:copy|move) (_\d+)',a['step'])
            if not m:return a
            a=definition(a,m[1])
    def operand(a):
        m=re.search(r'(?:copy|move) (_\d+)',a['step'])
        return m[1] if m else None
    origin=source(r,var)
    if not origin or 'PointerWithExposedProvenance'not in origin['step']:return None
    k=operand(origin)
    if not k or num(origin,k)!=base:return None
    before=source(origin,k)
    if not before or 'PointerExposeProvenance'not in before['step']:return None
    v=operand(before)
    if not v or ptr(before,v)!=base:return None
    a,key=addr(local(before,v)[1])
    if a!=base or key not in locate(before,base,result):return None
    mem=before['memory'][key]
    if key not in locate(r,base,result)or mem[:3]!=r['memory'][key][:3]:return None
    w=1 if p['byte'] and local(ctx.after(r),output)[0].endswith(' u8')else p['width']
    start=result-mem[2]
    if not 0<=start<=mem[1]-w or result%w!=0:return None
    # A wildcard does not supply an allocation id. Require the actual load to resolve
    # to the live allocation, using the displacement result instead of a bystander.
    for a,z,l,s in ctx.assigned(r'^(?:copy|move) \(\*|::read'):
        if a['n']<=r['n']or a['thread']!=r['thread']:continue
        m=re.search(r'(?:\(\*|(?:move |copy ))(_\d+)',s)
        if not m or ptr(a,m[1])!=result or source(a,m[1]) is not r:continue
        if any(key not in h['memory'] or h['memory'][key][:3]!=mem[:3] or
               any(e[1]=='deallocation'and e[2]==key for e in h['access'])
               for h in ctx.rows[before['n']:z['n']+1]):continue
        if not any(e[1:5]==['read',key,start,w] for e in z['access']):continue
        b=a['memory'][key][-1][2*start:2*(start+w)]
        if integer(b,w)is None or (octets(z,l)or'')[:2*w]!=b:continue
        ctx.note(a,exposure=before['n'],reconstruction=origin['n'],motion=r['n'],allocation=key,offset=start,width=w)
        return key
    return None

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
            step=1 if ('byte_'in op or 'addr'in op or p['byte']and ty.endswith(' u8')) else p['width']
            src=r
        elif ('PointerWithExposedProvenance' in s or '::with_exposed_provenance' in s)and result in maths:
            base,n,src=maths[result];step=1
        else:continue
        members=locate(src,base,result)
        rk=addr(local(z,k)[1])[1]
        candidates=[key for key in members if not rk or rk==key]
        owner=next(iter(candidates),None)
        if not owner and members:
            if typed and rk=='wildcard' and p['required'] and not p['store']:
                owner=wildcard_origin(ctx,r,var,base,result,k,p)
            elif 'PointerWithExposedProvenance'in s or '::with_exposed_provenance'in s:
                raw=re.search(r'(?:copy |move )(_\d+)',src['step'])
                key=addr(local(src,raw[1])[1])[1] if raw else None
                if key in members and key in locate(r,base,result)and members[key][:3]==r['memory'][key][:3]:
                    owner=key
        correct=(base+n*step==result)
        ops.append((r['n'],owner,base,result,correct,ty))
        ctx.note(r,operation=s,base=base,units=n,stride=step,obtained=result,object=owner,expected=base+n*step)

    accesses=[]
    for r in ctx.rows:
        z=ctx.after(r)
        if not z:continue
        s=r['step'];m=re.match(r'^(_\d+) = ',s);k=m[1]if m else None
        ty=local(z,k)[0]or''
        if not p['store']and '::as_ref' in s and 'Option<&'in ty:
            arg=re.search(r'\((?:copy |move )(_\d+)\)',s)
            if not arg:continue
            a=ptr(z,k);key,off,v=lookup(z,a)
            if key and ptr(r,arg[1])==a:
                w=1 if 'u8'in ty else p['width']
                accesses.append((r['n'],key,a,w,True,z['memory'][key][-1],z['memory'][key][-1],ty))
                ctx.note(r,reference=a,seen=v[:2*w])
        for a in z['access']:
            op,key,off,size=a[1:5]
            if key not in r['memory']or key not in z['memory']:continue
            old=r['memory'][key];new=z['memory'][key]
            if old[2]is None:continue
            before=old[-1];after=new[-1];address=old[2]+off
            if p['store']:
                if op!='write'or not re.search(r'^\(\*_\d+\) = |::write(?:::<.*>)?\(',s):continue
                ok=after==before[:2*off]+'00'*size+before[2*(off+size):]
                t=re.search(r'^\(\*(_\d+)\)|::write(?:::<.*>)?\((?:move |copy )(_\d+),',s)
                if t:ty=local(r,t[1]or t[2])[0]or''
            else:
                if op!='read'or ty not in ('u16','u8','i32')or not re.search(r' = (?:copy|move) \(\*|::read',s):continue
                ok=before==after and (octets(z,k)or'')[:size*2]==before[2*off:2*(off+size)]
            accesses.append((r['n'],key,address,size,ok,before,after,ty))
            ctx.note(r,storage=key,address=address,bytes=size,valid_effect=ok)
    if ctx.kind=='entry':return dict(motion=bool(ops)and (not p['required']or bool(accesses)))
    if not ops:return dict(bounded=False,endpoint=False,effect=False)
    time,root,base,result,right,t=ops[-1]
    width=1 if p['byte'] and t.endswith(' u8') else p['width']
    kind='u8'if width==1 else p['type']
    aligned=all(a[1]and a[4]for a in ops)and t.endswith(' '+kind) and result%width==0
    endpoint=False;effect=False
    if root:
        views=[r['memory'][root]for r in ctx.rows if r['n']>=time and root in r['memory']]
        linked=[e for e in accesses if e[0]>time and e[1]==root]
        live=bool(views)and (views[0][0]=='Stack'or sum(e[1]=='deallocation'and e[2]==root for e in ctx.access)==1)
        endpoint=(not p['required']and not linked)or bool(linked)and linked[0][2]==result and linked[0][3]==width and kind in linked[0][7]
        if not p['required']:
            effect=live and views[0][-1]==views[-1][-1]and all(x[4]for x in linked)and any(views[0][-1][n:n+8]=='2a000000' for n in range(0,2*views[0][1],8))
        elif linked:
            data=linked[0][5];prefix='0102' if width==1 else '01000200'
            effect=live and data.startswith(prefix)and linked[0][4]and linked[0][6]==views[-1][-1]and all(x[4]for x in linked)
        if views:ctx.note(ctx.rows[-1],allocation=root,first=views[0][-1],last=views[-1][-1],actual=result,element=kind)
    return dict(bounded=bool(aligned),endpoint=bool(endpoint),effect=bool(effect))
