from v2trace import *
def ty(r,k):return local(r,k)[0]or''
def isvec(t,base='i32',n=2):
    return t in (base+'x'+str(n),'std::simd::Simd<'+base+', '+str(n)+'>','core::simd::Simd<'+base+', '+str(n)+'>')
def arr(r,k,base='i32',n=2):
    b=octets(r,k)
    code={'i32':'i','u32':'I','u64':'Q','i64':'q','i8':'b','u8':'B','i16':'h','u16':'H','f32':'f','usize':'Q'}[base]
    size=struct.calcsize('<'+code)*2*n
    if b and len(b)>=size and '?'not in b[:size]:
        return list(struct.unpack('<'+code*n,bytes.fromhex(b[:size])))
def keys(s):return re.findall(r'(?:move |copy )(_\d+)',s)
def signed(n):return ((n+(1<<31))&0xffffffff)-(1<<31)
def evaluate(ctx,p):
    isany=p['reduce'];valid=[];results=[];post={};origins=[]
    for r,z,k,s in ctx.assigned('.*'):
        t=ty(z,k);ks=keys(s)
        if isany and 'Mask<i32, 2>'in t and arr(z,k):
            origins.append([-int(v!=0)for v in arr(z,k)])
        if isany and 'std::iter::Iterator>::any::'in s and ks and "bool>" in ty(r,ks[0]):
            raw=lookup(r,ptr(r,ks[0]))[2]
            if not raw or len(raw)<32:continue
            first=integer(raw,8);last=integer(raw[16:],8)
            if None in (first,last)or last-first!=2:continue
            data=lookup(r,first)[2]
            if not data or len(data)<4 or '?'in data[:4]:continue
            a=list(bytes.fromhex(data[:4]))
            if [-v for v in a]not in origins:continue
            valid.append(set(a)<={0,1});out=num(z,k);results.append(int(any(a))==out);post[k]=out
            ctx.note(r,iterator=a,observed=out)
        if ks and ks[0]in post:
            if s.startswith(('move ','copy ')):post[k]=post[ks[0]]
            if s.startswith(('BitXor(','BitAnd(','BitOr('))or re.search(r'::(?:bitxor|add|sub)\(',s):
                out=num(z,k)if isany else arr(z,k)
                results.append(out==post[ks[0]]);ctx.note(r,after=out,original=post[ks[0]])
        if isany and re.search(r'::(?:simd_reduce_any|any|reduce_or|simd_reduce_or)(?:::<.*>)?\(',s)and len(ks)==1:
            mt=ty(r,ks[0])
            if not (isvec(mt)or 'Mask<i32, 2>'in mt):continue
            a=arr(r,ks[0])
            if not a:continue
            out=num(z,k);good=int(any(a)) if t=='bool'else a[0]|a[1]
            valid.append(set(a)<={0,-1}and t in ('bool','i32'))
            results.append(out==good);post[k]=out;ctx.note(r,mask=a,value=out,expected=good)
        elif not isany and re.search(r'::(?:simd_select_bitmask|simd_select|select)(?:::<.*>)?\(',s) and len(ks)>=2 and isvec(t):
            if 'select_bitmask'in s:
                match=re.search(r'\((const \d+_u8|(?:move |copy )_\d+), ',s)
                bits=opval(r,match[1])[1] if match else None
                if bits is None:continue
                mask=[-((bits>>j)&1)for j in range(2)]
            else:
                if len(ks)!=3:continue
                mask=arr(r,ks[0])
            a,b=[arr(r,q)for q in ks[-2:]];out=arr(z,k)
            if not a or not b or not mask:continue
            good=[x if m else y for m,x,y in zip(mask,a,b)]
            valid.append(set(mask)<={0,-1}and all(isvec(ty(r,q))for q in ks[-2:]))
            results.append(out==good);post[k]=out;ctx.note(r,mask=mask,x=a,y=b,value=out,want=good)
    if ctx.kind=='entry':return dict(masked=bool(valid))
    return dict(truth=bool(valid)and all(valid),selected=bool(results)and all(results))
