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
    retcase=p['returning'];calls=[];trace=[];sound=declared=transferred=result=False
    children=ctx.frame(r'main::f')
    for r,z,k,s in ctx.assigned(r'^(?:move |copy )?_\d+\('):
        if r['fn']!='main':continue
        m=re.match(r'^(?:move |copy )?(_\d+)\((.*?)\) -> ',s)
        if not m:continue
        pointer=local(r,m[1])[0]or''
        if not pointer.startswith('fn('):continue
        nested=[f for f in children if r['n']<f['n']<z['n'] and ctx.ret(f) and ctx.ret(f)['n']<z['n']]
        calls.append(r['n'])
        if len(nested)!=1:continue
        f=nested[0];end=ctx.ret(f);inframe=ctx.rows[f['n']-1];outframe=ctx.after(inframe)
        if not outframe or not (end['n']<outframe['n']<=z['n']):continue
        step=inframe['step'];match=re.match(r'(_\d+) = .+?\((.*?)\) -> ',step)
        if not match:continue
        output=match[1];ty=local(end,'_0')[0]
        expected=local(outframe,output)[0]
        via=f['n']!=r['n']+1
        params=match[2];argtype=local(f,'_1')[0]if params else None
        signature='fn('+(argtype or '')+')'+(' -> '+ty if ty!='()'else'')
        target=ptr(r,m[1],r['_word'])
        ptr_return=pointer.split(' -> ',1)[1] if ' -> 'in pointer else '()'
        sound=bool(target and ty==expected and ptr_return==local(z,k)[0] and (via or signature==pointer))
        if retcase:
            declared=not params and ty=='u32'
            received=octets(outframe,output);sent=octets(end,'_0')
            result=bool(sent and sent==received and integer(received,4)==42)
            if via and result:
                forwarded=any(re.search(r'\b(?:copy|move) '+output+r'(?!\d)|&'+output+r'(?!\d)',q['step']) for q in ctx.rows[outframe['n']:z['n']] if q['fn']==inframe['fn'])
                result=forwarded
            trace=[sent,received,result]
        else:
            declared=argtype==p['param']and (ty=='()'if p['param']=='f32' else True)
            trace=argument(inframe,params,f)if params else []
            transferred=bool(trace and trace[-1])
            if declared and p['param']=='*const [i32]':
                w=f['_word'];b=octets(f,'_1')
                transferred=transferred and len(b)==4*w and integer(b[2*w:],w)is not None
        ctx.note(r,signature=signature,indirect_type=pointer,target=target,interval=[f['n'],end['n']],adapter=via,transfer=trace)
    active=bool(calls)
    if not active:ctx.note(ctx.rows[-1],indirect=calls,callees=[f['n'] for f in children])
    if ctx.kind=='entry':return dict(indirect=active)
    good=bool(sound and len(calls)==len(children)==1)
    return dict(convention=good,declared=declared,returned=result) if retcase else dict(convention=good,declared=declared,received=transferred)

