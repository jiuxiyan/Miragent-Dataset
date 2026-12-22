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
def evaluate(ctx,p):
    if ctx.kind=='entry':
        typed=[];roots=[]
        for r,a,k,s in ctx.assigned(p['mir']):
            args=arguments(r,s)
            dst=local(a,k)[0]
            if len(args)!=len(p['args']):continue
            types=[t for t,_ in args]
            typed.append((types,dst))
            valid=types==p['args'] and dst==p['result']
            roots.append(valid)
            ctx.note(r,arguments=types,local=dst,returned=octets(a,k),step=s)
        return dict(executed=bool(typed),operand_types=any(t==p['args']for t,d in typed),result_type=any(roots))
    samples=[];bad=False;values=[];previous=0
    for r in ctx.frame('__miragent_sample::<.+>'):
        operations=[z['step']for z in ctx.rows[previous:r['n']]if re.search(r'^_\d+ = '+p['mir'].lstrip('^'),z['step']) and z['thread']==r['thread'] and z['depth']==r['depth']-1]
        fast=any(re.search(r'::(?:f\w+_(?:fast|algebraic)|algebraic_\w+)(?:::|[(])',op)for op in operations)
        if not operations:bad=True
        previous=r['n']
        site=num(r,'_1');j=num(r,'_2');got_ty=r['fn'].split('::<',1)[1][:-1]
        y=num(r,'_3',got_ty)
        if j==0:
            values=[];samples.append(values)
        elif j is not None and values is not None and 1<=j<=len(p['expected']):
            target=p['expected'][j-1]
            if got_ty=='f32':
                val=target if floats(y,target,fast)else('float_bits',octets(r,'_3'))
            else:val=y
            if got_ty!=p['result']:val=['type',got_ty]
            if j!=len(values)+1:bad=True
            values.append(val)
        else:bad=True
        ctx.note(r,site=site,k=j,ty=got_ty,result=octets(r,'_3'))
    full=bool(samples) and not bad and all(len(z)==len(p['expected']) for z in samples)
    shown=next((z for z in samples if z!=p['expected']),samples[0] if samples else [])
    return dict(sample_domain=full,values=shown)
