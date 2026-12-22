from v2trace import *
def argument(r,expr,called):
    ty=local(called,'_1')[0];value=octets(called,'_1');w=r['_word']
    m=re.fullmatch(r'(?:move |copy )?(_\d+)',expr)
    if m:
        source=local(r,m[1])[0];raw=octets(r,m[1])
        return [source,raw,ty,value,bool(raw and '?'not in raw and ty==source and raw==value)]
    source,num0=opval(r,expr)
    if source=='f32':
        return [source,expr,ty,value,ty==source and struct.pack('<f',num0).hex()==value]
    return [source,expr,ty,value,bool(source and source==ty and num0==num(called,'_1'))]
def evaluate(ctx,p):
    origins=[];seen=[];matched=[];typed=[];transit=[]
    for r,z,k,s in ctx.assigned(r'.'):
        ty=local(z,k)[0] or ''
        if '(PointerCoercion('in s and ('ReifyFnPointer'in s or 'ClosureFnPointer'in s)and ty.startswith('fn('):
            origins.append([r['n'],ptr(z,k),ty,addr(local(z,k)[1])[1]])
        loaded=re.match(r'(?:move |copy )\(\*(_\d+)\)$',s)
        if loaded and ty.startswith('fn(') and local(r,loaded[1])[0]=='&'+ty:
            key,offset,b=lookup(r,ptr(r,loaded[1]))
            if key and r['memory'][key][0]=='Machine(Global)' and integer(b,r['_word'])==ptr(z,k) and any(e[1:5]==['read',key,offset,r['_word']]for e in z['access']):
                tag=addr(local(z,k)[1])[1]
                if tag:origins.append([r['n'],ptr(z,k),ty,tag])
        m=re.match(r'(?:move |copy )?(_\d+)\((.*?)\) -> ',s)
        if not m or r['fn']!='main':continue
        fp=local(r,m[1])[0]or''
        if not fp.startswith('fn('):continue
        a=ptr(r,m[1]);tag=addr(local(r,m[1])[1])[1]
        f=ctx.rows[r['n']+1];end=ctx.ret(f)
        if not a or f['depth']<=r['depth']or f['pc']!='bb0[0]'or not end or end['n']>=z['n']:continue
        seen.append(r['n'])
        source=[o for o in origins if o[1]==a and o[0]<r['n']and (not tag or not o[3] or tag==o[3])]
        matched.append(bool(source))
        out=local(end,'_0')[0];decl=source[0][2]if source else ''
        actual=local(f,'_1')[0] if m[2] else None
        real='fn('+(actual or '')+')'+(' -> '+out if out!='()'else'')
        same=decl==fp and local(z,k)[0]==out and (real==fp or '{closure' in f['fn'])
        typed.append(same and (not p['fixed']or fp=='fn(i32)'))
        arg=argument(r,m[2],f)if m[2]and '{closure' not in f['fn']else None
        passed=bool(not m[2] or arg and arg[-1] or '{closure'in f['fn'] and decl==fp)
        if p['fixed']:passed=bool(passed and arg and num(f,'_1')==42)
        answer=octets(end,'_0')
        returned=out=='()'or bool(answer and '?'not in answer and answer==octets(z,k))
        transit.append(passed and returned)
        ctx.note(r,original=source,invoked=fp,arrived=f['fn'],actual=real,argument=arg,result=[out,answer,local(z,k)[0],octets(z,k)])
    if ctx.kind=='entry':return dict(invoke=bool(seen))
    return dict(source=bool(seen)and all(matched),signature=bool(seen)and all(typed),delivered=bool(seen)and all(transit))

