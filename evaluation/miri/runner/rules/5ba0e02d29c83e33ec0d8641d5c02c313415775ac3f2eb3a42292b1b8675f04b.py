from v2trace import *
def bits(x):return struct.unpack('<I',struct.pack('<f',x))[0]
def f32(x):return struct.unpack('<f',struct.pack('<f',x))[0]
def floats(value,exp,fast):
    if not isinstance(value,(int,float)):return False
    if not math.isfinite(value)or not math.isfinite(exp):return value==exp or(math.isnan(value) and math.isnan(exp))
    if not fast or exp==0:return exp==value
    absolute=bits(abs(exp)); a,b=[struct.unpack('<f',struct.pack('<I',idx))[0]for idx in [absolute-1,absolute+1]]
    ulp=f32(f32(b-a)/2)
    return value in {f32(exp+f32(i*ulp))for i in range(-4,5)}
def arguments(r,s):
    cast=re.match(r'^(.*?) as ([ui]\d+) \((?:FloatToInt|IntToInt|IntToFloat)\)',s)
    if cast:return [opval(r,cast[1])]
    call=re.search(r'\(([^()]*)\)(?: -> .*)?$',s)
    if not call:return []
    args=call[1].split(', ')
    out=[]
    for arg in args:
        t,v=opval(r,arg)
        if not t:
            typ=re.match(r'const (?:.+?::<impl )?([iu]\d+)>?::(MIN|MAX)',arg)
            if typ:
                t=typ[1];w=int(t[1:])-int(t[0]=='i')
                v=(-(1<<w) if t[0]=='i' else 0) if typ[2]=='MIN'else (1<<w)-1
        out.append((t,v))
    return out
legacy_args=arguments
def arguments(r,s):
    a=legacy_args(r,s)
    if a and all(t for t,v in a):return a
    # Type inference for constants printed with an explicit MIR type.
    m=re.search(r'\(([^()]*)\)(?: -> .*)?$',s)
    if not m:return a
    out=[]
    for t in m[1].split(', '):
        ty,value=opval(r,t)
        if ty is None:
            c=re.search(r'const (?:.+?::<impl )?([iu]\d+)>?::(MIN|MAX)',t)
            if c:
                ty=c[1];width=int(ty[1:])-int(ty.startswith('i')); value=(-(1<<width)if ty.startswith('i')else 0) if c[2]=='MIN'else(1<<width)-1
        out.append((ty,value))
    return out
def ok_types(types,wanted):
    return len(types)==len(wanted) and all(t in w if type(w)==list else t==w for t,w in zip(types,wanted))
def result_form(t,base):
    if t==base:return 'scalar'
    if t in ('std::option::Option<'+base+'>','core::option::Option<'+base+'>','Option<'+base+'>'):return 'optional'
    if t=='('+base+', bool)':return 'flagged'
    if t=='('+base+', '+base+')':return 'pair'
    return None
def sample_value(r,t,base):
    kind=result_form(t,base)
    if kind=='scalar':return num(r,'_3',t)
    b=octets(r,'_3')
    if not b:return None
    if not kind:return ['type',t]
    w=int(base[1:])//8
    val=lambda h:integer(h,w,signed=base.startswith('i'))
    if kind=='optional':
        if integer(b,1)!=1:return ['missing']
        return val(b[w*2:])
    if kind=='flagged':
        if integer(b[w*2:],1)!=0:return ['flag']
        return val(b)
    if kind=='pair':
        if val(b[w*2:]) not in (0,-1):return ['high']
        return val(b)
def events(ctx,p):
    kind=p['mir'];seen=[]
    for r,a,k,s in ctx.assigned(kind):
        args=arguments(r,s)
        t=local(a,k)[0]or''
        types=[ty for ty,v in args]
        if p.get('carry')and len(types)==len(p['args'])+1 and types[-1]in('bool',p['result']):
            types=types[:-1];args=args[:-1]
        if len(types)!=len(p['args']):continue
        seen.append((r,a,k,s,types,[v for ty,v in args],t))
    return seen
def evaluate(ctx,p):
    stats=events(ctx,p)
    if ctx.kind=='entry':
        typed=[];res=[]
        for r,a,k,s,types,args,t in stats:
            ok=ok_types(types,p['args']);typed.append(ok)
            res.append(ok and bool(result_form(t,p['result'])))
            ctx.note(r,arguments=types,destination=t,returned=octets(a,k),step=s)
        return dict(executed=bool(stats),operand_types=any(typed),result_type=any(res))
    samples=[];bad=False;values=[];previous=0;inputs=[];observed=[]
    for r in ctx.frame('__miragent_sample::<.+>'):
        site=num(r,'_1');j=num(r,'_2');got_ty=r['fn'].split('::<',1)[1][:-1]
        candidates=[ev for ev in stats if previous<=ev[0]['n']<r['n'] and ev[0]['thread']==r['thread'] and ev[0]['depth']==r['depth']-1 and ok_types(ev[4],p['args'])and result_form(ev[-1],p['result'])]
        if not candidates:bad=True
        previous=r['n']
        fast=any(re.search(r'::(?:f\w+_(?:fast|algebraic)|algebraic_\w+)(?:::|[(])',ev[3])for ev in candidates)
        y=sample_value(r,got_ty,p['result'])
        if j==0:
            values=[];samples.append(values)
        elif j is not None and 1<=j<=len(p['expected']):
            target=p['expected'][j-1]
            expected_inputs=p['vectors'][j-1]
            inputs.append(any(ev[5]==expected_inputs for ev in candidates))
            if got_ty=='f32':
                val=target if floats(y,target,fast)else['float_bits',octets(r,'_3')]
            else:val=y
            if j!=len(values)+1:bad=True
            values.append(val)
        else:bad=True
        ctx.note(r,site=site,k=j,ty=got_ty,result=octets(r,'_3'),operations=[ev[0]['n']for ev in candidates])
    full=bool(samples) and not bad and all(len(z)==len(p['expected']) for z in samples)
    shown=next((z for z in samples if z!=p['expected']),samples[0] if samples else [])
    return dict(sample_domain=full,operands=bool(inputs)and all(inputs),values=shown)

# Extend the scalar observer with the explicit flag, carry and split-word forms.
scalar_check=evaluate
default_form=result_form
def result_form(t,base):
    if base.startswith('i')and t=='(u'+base[1:]+', '+base+')':return 'signedwide'
    return default_form(t,base)
default_value=sample_value
def sample_value(r,t,base):
    kind=result_form(t,base)
    if kind in('signedwide','pair'):
        w=int(base[1:])//8
        b=octets(r,'_3')
        if not b:return ['missing']
        lo=integer(b,w);hi=integer(b[2*w:],w,kind=='signedwide')
        if None in (hi,lo):return ['unset']
        return hi*2**(8*w)+lo
    return default_value(r,t,base)
def direct(ctx,p):
    vals=[]
    for r,z,k,s in ctx.assigned(r'::(?:carrying_add|carrying_mul|borrowing_sub)\('):
        if not p.get('extension')or not re.match(r'^(?:std|core)::num::<impl [^>]+>::'+p['extension']+r'\(',s):continue
        t=p['result'];w=int(t[1:]);width=w//8
        args=arguments(r,s)
        if len(args)!=3:continue
        x,y,q=args
        if x[0]!=t or y[0]!=t or x[1]is None or y[1]is None:continue
        if 'const false)'in s:q=('bool',0)
        if q[1]!=0:continue
        ty=local(z,k)[0];b=octets(z,k)
        if not b:continue
        expected,flag=None,None
        if 'carrying_mul'in s:
            if q[0]!=t or result_form(ty,t)not in('pair','signedwide'):continue
            expected=x[1]*y[1]
            lo=integer(b,width);hi=integer(b[2*width:],width,t.startswith('i'))
            if None in (lo,hi):continue
            good=lo+(hi<<w)==expected
        else:
            if q[0]!='bool' or result_form(ty,t)!='flagged':continue
            expected=x[1]+y[1]if 'carrying_add'in s else x[1]-y[1]
            lower=-2**(w-1)if t[0]=='i'else 0
            flag=not lower<=expected<lower+2**w
            good=integer(b,width)==expected%(2**w)and integer(b[2*width:],1)==int(flag)
        ctx.note(r,op=s,args=[x[1],y[1],q[1]],returned=b,math=expected,flag=flag)
        vals.append(bool(good))
    return vals
def expanded(ctx,p):
    # The two shifts and the OR must all execute. Match typed inputs, shift widths,
    # intermediate bit patterns, and the value delivered by the final operation.
    left=[];right=[];good=[]
    for r,z,k,s in ctx.assigned(r'^(?:Shl|Shr|BitOr)\(|::(?:wrapping_shr|checked_shl|wrapping_shl|checked_shr)\('):
        args=arguments(r,s)
        if len(args)!=2:continue
        (tx,x),(ty,y)=args
        if tx!='u32' or x is None or y is None:continue
        if s.startswith('BitOr('):
            if ty!='u32' or local(z,k)[0]!='u32':continue
            for a,n,va in left:
                for b,m,vb in right:
                    if n+m!=32 or {va,vb}!={x,y}:continue
                    correct=(((a<<32)|b)>>m)&0xffffffff
                    actual=num(z,k)
                    good.append(actual==correct);ctx.note(r,high=a,low=b,shift=n,other=m,actual=actual,combined=correct)
            left=[];right=[]
            continue
        if not 0<y<32:continue
        if 'Shl'in s or '_shl('in s:
            value=(x<<y)&0xffffffff;buf=left
        else:value=x>>y;buf=right
        actual=num(z,k)if local(z,k)[0]=='u32'else None
        if result_form(local(z,k)[0],'u32')=='optional':
            data=octets(z,k)
            if data and integer(data,1)==1:actual=integer(data[8:],4)
        if value==actual:buf.append((x,y,actual));ctx.note(r,operand=x,shift=y,value=actual)
    return good
def evaluate(ctx,p):
    ext=direct(ctx,p) if 'u32'!=p.get('funnel')else expanded(ctx,p)
    if ext and not ctx.frame('__miragent_sample::<.+>'):
        if ctx.kind=='entry':return dict(executed=True,operand_types=True,result_type=True)
        return dict(sample_domain=True,operands=True,values=all(ext))
    obs=scalar_check(ctx,p)
    if ctx.kind=='behavior':obs['values']=obs['values']==p['expected']
    return obs
