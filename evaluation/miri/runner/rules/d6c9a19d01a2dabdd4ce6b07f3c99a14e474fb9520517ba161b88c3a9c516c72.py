from v2trace import *
def step(ty):
    m=re.search(r'\*(?:mut|const) [iu](\d+|size)$',ty or '')
    if not m:return 0
    return 8 if m[1]=='size' else int(m[1])//8
def infer(r,k):
    t=local(r,k)[0]
    if t not in ('usize','isize','(usize, bool)','(isize, bool)'):return None
    b=octets(r,k)
    if not b:return None
    if t.startswith('(')and integer(b[16:],1)!=0:return None
    return integer(b,8,'isize'in t)
def evaluate(ctx,p):
    addrs={};seen=[];valid=[];observed=[];results={}
    for r,z,k,s in ctx.assigned('.*'):
        t=local(z,k)[0]or''
        if 'PointerExposeProvenance' in s or re.search(r'::(?:addr|expose_provenance)\(',s):
            src=re.search(r'(?:move |copy )(_\d+)',s)
            if src and t in ('usize','isize'):
                pt=local(r,src[1])[0] or ''
                if pt.startswith('*')and num(z,k)==ptr(r,src[1]):
                    addrs[num(z,k)]=max(1,step(pt));ctx.note(r,source=pt,address=num(z,k))
        is_ptr=re.search(r'::(?:ptr_|byte_)?offset_from(_unsigned)?(?:::<.*>)?\((?:copy |move )(_\d+), (?:move |copy )(_\d+)\)',s)
        if is_ptr and s.startswith(('std::ptr::','core::ptr::','std::intrinsics::','core::intrinsics::')):
            a,b=is_ptr[2],is_ptr[3]
            if not all((local(r,v)[0]or'').startswith('*')for v in (a,b)):continue
            x,y=ptr(r,a),ptr(r,b)
            if None in (x,y):continue
            w=1 if 'byte_offset_from'in s else step(local(r,a)[0])
            expected='usize'if is_ptr[1]else'isize'
            owners=[i for i,m in r['memory'].items() if m[2]is not None and m[2]<=min(x,y) and max(x,y)<=m[2]+m[1]]
            valid.append(bool(w and (owners or x==y)and (x-y)%w==0 and (expected=='isize'or x>=y)))
            actual=infer(z,k);want=(x-y)//w if w else None
            observed.append(want is not None and actual==want and t==expected)
            results[k]=(actual,{want,x-y})
            seen.append(True);ctx.note(r,method=s,x=x,y=y,allocation=owners,width=w,got=actual,want=want)
            continue
        sub=re.match(r'Sub(?:WithOverflow)?\(([^,]+), ([^)]*)\)',s)
        if sub:
            ta,x=opval(r,sub[1]);tb,y=opval(r,sub[2])
            if x in addrs and y in addrs and ta==tb and ta in ('usize','isize'):
                actual=infer(z,k)
                allowed={x-y}
                if addrs[x]==addrs[y]and(x-y)%addrs[x]==0:allowed.add((x-y)//addrs[x])
                valid.append(ta=='isize'or x>=y)
                observed.append(actual==x-y)
                results[k]=(actual,allowed)
                seen.append(True);ctx.note(r,addresses=[x,y],integer=True,got=actual,units=sorted(allowed))
                continue
        # Track the observed value through simple copies and checked arithmetic tuple extraction.
        m=re.fullmatch(r'(?:move |copy )\(?(_\d+)(?:\.0: [iu]size\))?',s)
        if m and m[1]in results and infer(z,k)==results[m[1]][0]:
            results[k]=results[m[1]];continue
        div=re.match(r'(?:Div|Rem|Mul|Add|Sub|Shr|Shl|BitXor)(?:WithOverflow)?\((?:move |copy )(_\d+), ',s)
        if div and div[1]in results and num(r,div[1])==results[div[1]][0]:
            result=infer(z,k);allowed=results[div[1]][1]
            observed.append(result in allowed);results[k]=(result,allowed)
            ctx.note(r,conversion=s,computed=result)
    if ctx.kind=='entry':return dict(measured=bool(seen))
    return dict(bounds=bool(valid)and all(valid),distance=bool(observed)and all(observed))
