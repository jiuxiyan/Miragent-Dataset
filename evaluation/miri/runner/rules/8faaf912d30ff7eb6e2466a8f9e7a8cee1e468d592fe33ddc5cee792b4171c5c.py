from v2trace import *
def evaluate(ctx,p):
    sources=[];raw={};reads=[]
    width=ctx.rows[0]['_word']
    for r,z,k,s in ctx.assigned(r'.'):
        if r['fn']!='main':continue
        t=local(z,k)[0];n=r['n']
        if t=='fn()' and ('ReifyFnPointer' in s or 'ClosureFnPointer' in s):
            sources.append([n,ptr(z,k,width),s.split(' as ')[0]])
        field=re.search(r'\((_[0-9]+)\.1: \[fn\(\); 1\]\)',s)
        if field and local(r,field[1])[0]=='MyUninit':
            payload=integer(octets(r,field[1]),width)
            if s.startswith('&raw const '):
                location=ptr(z,k,width);obj,off,_=lookup(z,location)
                if obj and obj==alloc(r,field[1])[0]:raw[location]=(payload,obj,off,n)
                continue
            if not s.startswith(('move ','copy ')) or t!='[fn(); 1]':continue
            origin=n
        elif '::read' in s and t=='[fn(); 1]':
            inputs=re.findall(r'(?:move|copy) (_\d+)',s)
            location=ptr(r,inputs[0],width)if inputs else None
            if location not in raw:continue
            payload,obj,off,origin=raw[location]
            if not any(e[1:5]==['read',obj,off,width] for e in z['access']):continue
            if integer(lookup(r,location)[2],width)!=payload:continue
        else:continue
        output=integer(octets(z,k),width)
        binds=[e for e in sources if e[0]<origin and e[1]and e[1]==payload==output]
        reads.append(bool(binds))
        ctx.note(r,source=binds,field_at=origin,initialized_value=payload,observed=output,ty=t)
    if ctx.kind=='entry':return dict(projection=bool(reads) and all(reads))
    values=sample(ctx,4)
    order=[f['fn'] for f in ctx.calls if f['fn'] in ('r27_first','r27_second') and ctx.ret(f)]
    return dict(association=bool(reads)and all(reads)and order==['r27_first','r27_second']and values[:2]==[29,89],
                layout=values[2:]==[width,width])

def sample(ctx,n):
    calls=ctx.frame('r27_capture')
    if len(calls)!=1 or not ctx.ret(calls[0]):return []
    f=calls[0];args=['_'+str(j+1)for j in range(n)]
    vals=[integer(octets(f,k),8,True) for k in args if local(f,k)[0]=='i64']
    ctx.note(f,words=vals)
    return vals
