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
        if got_ty in ('f32','f64') and any(' (IntToFloat)'in s['step']for s in ctx.rows[previous:r['n']] if s['depth']==r['depth']-1):
            previous=r['n']
            continue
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

plain_operand=opval
def opval(r,arg):
    m=re.fullmatch(r'const (?:core::f64::<impl f64>|f64)::(MIN|MAX)',arg)
    if m:return 'f64',float.fromhex((''if m[1]=='MAX'else'-')+'0x1.fffffffffffffp+1023')
    return plain_operand(r,arg)
