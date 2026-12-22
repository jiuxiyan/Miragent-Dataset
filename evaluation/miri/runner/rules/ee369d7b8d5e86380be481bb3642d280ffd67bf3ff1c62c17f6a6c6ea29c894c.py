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
def calc(op,a,b,c=None):
    if op in ('div','rem'):
        if b==0 or (a==-2**31 and b==-1):return None
        q=(-1 if (a<0)!=(b<0)else 1)*(abs(a)//abs(b))
        return q if op=='div'else a-q*b
    if op in ('shl','shr'):
        if not 0<=b<32:return None
        return signed(a*(2**b))if op=='shl'else a//(2**b)
    if op in ('funnel_shl','funnel_shr')and c is not None and 0<=c<32:
        word=((a&0xffffffff)<<32)|(b&0xffffffff)
        return signed(word>>(32-c if op=='funnel_shl'else c))
def vector(ctx,p):
    op=p['op'];records=[];parts=[];post={};ok=[]
    for r,z,k,s in ctx.assigned('.*'):
        ks=keys(s);t=ty(z,k)
        if t=='[i32; 2]' and s.startswith('[')and len(parts)>=2:
            vals=arr(z,k)
            if vals:
                want=[v[1]for v in parts[-2:]]
                records.append((True,vals==want and all(g for _,__,g in parts[-2:])))
                ctx.note(r,reassembled=vals,want=want);parts=[]
        if isvec(t)and len(ks)>=1 and ks[0]in post and re.search(r'::(?:bitxor|add|sub|mul|simd_xor|simd_add|simd_sub)(?:::<[^()]*>)?\(',s):
            prev=post[ks[0]]
            if arr(r,ks[0])==prev:
                out=arr(z,k);ok.append(out==prev);post[k]=out
                ctx.note(r,transformed=out,from_result=prev)
        if len(ks)==1 and ks[0]in post and isvec(t)and s.startswith(('move ','copy ')):post[k]=post[ks[0]]
        exact=('::simd::simd_'+op+'::'in s and s.startswith(('std::intrinsics::','core::intrinsics::')))
        trait=('::ops::'in s and ' as 'in s and '::'+op+'(' in s)
        if isvec(t)and (exact or trait)and len(ks)in(2,3)and all(isvec(ty(r,x))for x in ks):
            args=[arr(r,x)for x in ks];out=arr(z,k)
            if any(a is None for a in args):continue
            want=[calc(op,*a) for a in zip(*args)]
            records.append((None not in want,out==want));post[k]=out
            ctx.note(r,arguments=args,actual=out,expected=want)
        elif t=='u32' and op.startswith('funnel')and '::'+op+'('in s and len(ks)==3:
            inp=[num(r,x)for x in ks];actual=signed(num(z,k));want=calc(op,*inp)
            parts.append((actual,want,want==actual));ctx.note(r,scalar=inp,actual=actual,expected=want)
        elif t=='i32'and op in ('div','rem','shl','shr')and s.startswith(op.capitalize()+'(')and len(ks)==2:
            inp=[num(r,x)for x in ks];actual=num(z,k);want=calc(op,*inp)
            parts.append((actual,want,want==actual));ctx.note(r,scalar=inp,actual=actual,expected=want)
    return bool(records),bool(records)and all(v[0]for v in records),bool(records)and all(v[1] for v in records)and all(ok)
def cast(ctx,p):
    source=[];converted=[];valid=[];results=[];post={}
    def saturate(x):return 0 if math.isnan(x)else max(-2**31,min(2**31-1,math.trunc(x)if math.isfinite(x)else (2**31 if x>0 else -2**31)))
    for r,z,k,s in ctx.assigned('.*'):
        t=ty(z,k);ks=keys(s)
        if isvec(t,'f32'):source.append(arr(z,k,'f32'))
        elif t=='i32'and '(FloatToInt)'in s and len(ks)==1 and ty(r,ks[0])=='f32':
            x=num(r,ks[0]);val=num(z,k)
            if x is not None:converted.append((x,val,saturate(x)))
        elif isvec(t)and len(ks)==1 and isvec(ty(r,ks[0]),'f32')and re.search(r'::(?:to_int_unchecked|cast|simd_cast|simd_as)::',s):
            a=arr(r,ks[0],'f32')
            if not a:continue
            target=[saturate(x)for x in a];actual=arr(z,k)
            legal=all(math.isfinite(x)and -2**31<=int(x)<2**31 for x in a)
            valid.append(legal or not('unchecked'in s or 'simd_cast'in s));results.append(actual==target);post[k]=actual
            ctx.note(r,source=octets(r,ks[0]),target=target,result=actual)
        elif isvec(t)and '::from_array('in s and len(converted)>=2:
            a=converted[-2:];inp=[x[0]for x in a];out=[x[1]for x in a];want=[x[2]for x in a]
            valid.append(inp in source);results.append(arr(z,k)==out==want);post[k]=out
            ctx.note(r,map_result=out,want=want,vector=arr(z,k))
        elif isvec(t)and ks and ks[0]in post and re.search(r'::(?:add|sub|bitxor|mul)\(',s):
            out=arr(z,k);results.append(out==post[ks[0]]);ctx.note(r,adjusted=out,prev=post[ks[0]])
    return bool(valid),bool(valid)and all(valid),bool(results)and all(results)
def extract(ctx,p):
    items=[];refs={};arrays={};post={};valid=[];results=[]
    for r,z,k,s in ctx.assigned('.*'):
        ks=keys(s);t=ty(z,k)
        if isvec(t,'i32',4):items.append(arr(z,k,'i32',4))
        ix=None;lanes=None;got=None
        if '::simd_extract::'in s and ks and isvec(ty(r,ks[0]),'i32',4)and t=='i32':
            lanes=arr(r,ks[0],'i32',4)
            m=re.search(r', (const \d+_u32|(?:move |copy )_\d+)\)',s)
            if m:ix=opval(r,m[1])[1]
            got=num(z,k)
        elif '::extract::<'in s and ks and isvec(ty(r,ks[0]),'i32',4):
            lanes=arr(r,ks[0],'i32',4);m=re.search(r'::extract::<(\d+), 1>',s)
            if m:ix=int(m[1]);got=integer(octets(z,k),4,signed=True)
        elif t=='&i32' and '::index('in s and ks and 'Simd<i32, 4>'in ty(r,ks[0]):
            base=ptr(r,ks[0]);dest=ptr(z,k);v=lookup(r,base)[2]
            if v and len(v)>=32 and '?'not in v[:32]:
                lanes=list(struct.unpack('<4i',bytes.fromhex(v[:32])));ix=(dest-base)//4
                refs[dest]=(lanes,ix)
            continue
        elif t=='i32'and re.match(r'(?:copy|move) (?:\(\*)?_\d+',s):
            m=re.search(r'(?:\(\*)?(_\d+)\)?(?:\[(_\d+)\])?',s)
            if not m:continue
            var=m[1]
            if m[2] and '[i32; 4]' in ty(r,var):
                if ty(r,var).startswith('&'):
                    data=lookup(r,ptr(r,var))[2]
                    if data and len(data)>=32 and '?'not in data[:32]:lanes=list(struct.unpack('<4i',bytes.fromhex(data[:32])))
                else:lanes=arr(r,var,'i32',4)
                ix=num(r,m[2]);got=num(z,k)
            elif ty(r,var)=='&i32'and ptr(r,var)in refs:
                lanes,ix=refs[ptr(r,var)];got=num(z,k)
            elif var in post:post[k]=post[var]
        elif ks and ks[0]in post and re.search(r'^(?:BitXor|Add|Sub|Mul|Neg)',s):
            got=integer(octets(z,k),4,True);results.append(got==post[ks[0]]);ctx.note(r,adjusted=got,wanted=post[ks[0]])
        if lanes is None or ix is None or got is None:continue
        valid.append(0<=ix<4 and lanes in items);results.append(0<=ix<4 and got==lanes[ix])
        post[k]=got;ctx.note(r,index=ix,data=lanes,observed=got)
    return bool(valid),bool(valid)and all(valid),bool(results)and all(results)
def evaluate(ctx,p):
    f={'cast':cast,'extract':extract}.get(p['op'],vector)
    actual,domain,out=f(ctx,p)
    if ctx.kind=='entry':return dict(vector_operation=actual)
    return dict(lane_domain=domain,lanes=out)
