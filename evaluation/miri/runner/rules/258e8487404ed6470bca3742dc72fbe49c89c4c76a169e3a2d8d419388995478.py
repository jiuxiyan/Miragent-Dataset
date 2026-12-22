from v2trace import *
def evaluate(ctx,p):
    w=ctx.rows[0]['_word'];result=[]
    for r,z,k,s in ctx.assigned(r'\(Transmute\)|::from_raw_parts'):
        dt=local(z,k)[0]or''
        if dt not in ('&MySlice','&mut MySlice','*const MySlice','*mut MySlice'):continue
        args=re.findall(r'(?:move |copy )(_\d+)',s)
        if not args:continue
        raw=octets(z,k)or'';base=integer(raw,w);length=integer(raw[2*w:],w)
        src=octets(r,args[0])or'';a=integer(src,w)
        if '(Transmute)'in s:
            meta=integer(src[2*w:],w)
        else:
            m=re.search(r', ((?:(?:move|copy) )?_\d+|const \d+_usize)\)',s)
            meta=opval(r,m[1])[1]if m else None
        key,off,b=lookup(z,base);mem=z['memory'].get(key)
        before=lookup(r,a)
        same=bool(key and base and base==a and before[:2]==(key,off)and length==meta and length is not None)
        extent=((length+15)//8)*8 if length is not None else 0
        ok=bool(mem and length is not None and 8<=extent<(1<<(8*w-1))and base%8==0 and off+extent<=mem[1]and len(b)>=2*(length+8)and '?'not in b[:2*(length+8)])
        freed=[ [q['n'],ev[3],ev[4]] for q in ctx.rows for ev in q['access'] if ev[1:3]==['deallocation',key] ]
        accesses=[q['n']for q in ctx.rows[z['n']:]if any(ev[1:3]==['read',key]for ev in q['access'])]
        valid=bool(mem and (len(freed)==1 and freed[0][1:]==[0,mem[1]]if mem[0]=='Machine(Rust)'else len(freed)<=1)and (not freed or freed[0][0]>=max(accesses+[z['n']+1])))
        result.append([same,ok,valid])
        ctx.note(r,where=[key,off,base],storage=mem[:3]if mem else None,arguments=[a,meta],length=length,extent=extent,reads=accesses,free=freed)
    if ctx.kind=='entry':return dict(construct=bool(result))
    return {k:bool(result) and all(a[j]for a in result)for j,k in enumerate(['metadata','bounds','lifetime'])}
