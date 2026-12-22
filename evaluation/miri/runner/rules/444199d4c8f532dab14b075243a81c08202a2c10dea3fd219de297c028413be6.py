from v2trace import *
def evaluate(ctx,p):
    events=[];w=ctx.rows[0]['_word'];output=False
    for r in ctx.rows:
        if r['fn']!='f':continue
        m=re.match(r'tailcall g\((?:move |copy )(_\d+)\)',r['step'])
        if not m or r['n']+1>=len(ctx.rows):continue
        f=ctx.rows[r['n']+1];end=ctx.ret(f)
        if not end or f['fn']!='g' or f['pc']!='bb0[0]':continue
        a,key=addr(local(r,m[1])[1]);arg,source=addr(local(f,'_1')[1])
        live=bool(a and a%4==0 and key and a==arg and key==source and local(r,m[1])[0]==local(f,'_1')[0]=='*const i32')
        loads=[];bad=[]
        for q in ctx.rows[f['n']:end['n']]:
            z=ctx.after(q)
            if not z or z['n']>end['n']:continue
            if re.search(r'::_e?print\(',q['step']):output=True
            for t,op,obj,off,size,where,*_ in z['access']:
                mem=z['memory'].get(obj)or q['memory'].get(obj)
                if op=='write' and (obj==key or mem and mem[0]=='Machine(Global)'):bad.append([q['n'],obj])
                if op!='read' or obj!=key or where!=a or size!=4 or not mem:continue
                p0=re.match(r'(_\d+) = ',q['step'])
                if p0 and local(z,p0[1])[0]=='i32':
                    loads.append([q['n'],obj,off,integer(mem[-1][2*off:],4,True),num(z,p0[1])])
        correct=live and bool(loads)and all(v[-2]is not None and v[-2]==v[-1]for v in loads)
        events.append([bool(loads),correct,not bad])
        ctx.note(r,passed=[a,key],received=[arg,source],reads=loads,writes=bad)
    if ctx.kind=='entry':return dict(execute=bool(events and all(a[0]for a in events)))
    scope=len(events)==len(ctx.frame('f'))==len(ctx.frame('g'))and len(events)>=6
    return dict(object=bool(scope and all(a[1]for a in events)),readonly=bool(events and not output and not ctx.stdout and all(a[2]for a in events)))
