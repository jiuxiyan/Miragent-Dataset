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
    target=p['param'];width=p['width'];unit=p['unit']
    real=[];observed=[];observations=[]
    for r,z,key,s in ctx.assigned(r'^(?:copy |move )?_\d+\('):
        if r['fn']!='main':continue
        m=re.match(r'(?:copy |move )?(_\d+)\((.*)\) -> ',s)
        if not m:continue
        fp=local(r,m[1])[0]or''
        if not fp.startswith('fn(') or not ptr(r,m[1],r['_word']):continue
        real.append(r['n'])
        nested=[f for f in ctx.frame('main::f') if r['n']<f['n']<z['n'] and ctx.ret(f) and ctx.ret(f)['n']<z['n']]
        if len(nested)!=1:continue
        f=nested[0];end=ctx.ret(f);call=ctx.rows[f['n']-1];resume=ctx.after(call)
        if not resume or resume['n']>z['n']:continue
        act=re.match(r'(_\d+) = .+?\((.*?)\) -> ',call['step'])
        if not act:continue
        typ=local(f,'_1')[0] if act[2] else ''
        out=local(end,'_0')[0];sig='fn('+(typ or '')+')'+(' -> '+out if out!='()'else'')
        wrapper=call['n']!=r['n']
        frame=bool((wrapper or sig==fp) and local(resume,act[1])[0]==out)
        if out!='()':
            raw=octets(end,'_0')
            frame=frame and bool(raw and '?'not in raw and octets(resume,act[1])==raw)
        declared=typ==target and (not unit or out=='()')
        if target:
            values=argument(call,act[2],f) if act[2] else []
            bits=bool(values and values[-1] and len(values[3])==width*2)
        else:
            values=[act[2],out,local(resume,act[1])[0]]
            bits=bool(not act[2]and out==local(resume,act[1])[0]=='()')
        observations.append([frame,declared,bits]);observed.append(f['n'])
        ctx.note(r,pointer=fp,callee_type=sig,adapter=wrapper,argument=values,extent=[f['n'],end['n']],out=out)
    if ctx.kind=='entry':return dict(via_pointer=bool(real))
    matched=bool(real and len(real)==len(observations) and observed==[r['n']for r in ctx.frame('main::f')])
    return dict(frames=matched and all(o[0]for o in observations),declaration=matched and all(o[1]for o in observations),transfer=matched and all(o[2]for o in observations))

