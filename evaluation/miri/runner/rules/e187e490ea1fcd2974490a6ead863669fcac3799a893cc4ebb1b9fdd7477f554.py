from v2trace import *
def evaluate(ctx,p):
    tp='std::num::NonZero<u32>';fp='fn('+tp+')';pointers=[];cast=[];outer=[];inner=[];printed=[]
    for r,z,k,s in ctx.assigned(r'.'):
        args=re.findall(r'(?:move |copy )(_\d+)',s);n=r['n']
        if r['fn']=='main':
            if s.startswith('f as fn(u32)')and 'ReifyFnPointer'in s:pointers.append([n,ptr(z,k)])
            if args and local(z,k)[0]==fp and '(Transmute)'in s and local(r,args[0])[0]=='fn(u32)':
                cast.append([n,ptr(r,args[0]),ptr(z,k)])
            if args and s.startswith('call('):
                f=ctx.rows[n+1]
                if f['fn']=='call' and ctx.ret(f) and local(f,'_1')[0]==fp:
                    outer.append([n,z['n'],ptr(r,args[0]),ptr(f,'_1')])
        if r['fn']=='call':
            m=re.match(r'(?:move |copy )?(_\d+)\((?:copy |move )(\(\*)?(_\d+)\)?\) -> ',s)
            if not m or local(r,m[1])[0]!=fp:continue
            f=ctx.rows[n+1];end=ctx.ret(f)
            if f['fn']!='f' or not end or end['n']>=z['n']:continue
            t=local(r,m[3])[0]
            if m[2]:
                obj,o,b=lookup(r,ptr(r,m[3]));read=bool(obj and any(ev[1:5]==['read',obj,o,4]for ev in f['access']+z['access']))
                ok=read and t in ('*const '+tp,'*mut '+tp);arg=integer(b,4)
            else:ok=t==tp;arg=integer(octets(r,m[3]),4)
            val=num(f,'_1')
            inner.append([n,z['n'],ptr(r,m[1]),arg,val,bool(ok and local(f,'_1')[0]=='u32')])
        if r['fn']=='f'and 'std::io::_print('in s:
            printed.append(n)
    ctx.note(ctx.rows[-1],source=pointers,cast=cast,call=outer,invocations=inner,printing=printed)
    if ctx.kind=='entry':return dict(invoke=bool(cast and outer and inner))
    match=argument=output=False
    if len(cast)==len(outer)==len(inner)==len(ctx.frame('call'))==len(ctx.frame('f'))==1:
        t,src,out=cast[0];n,j,x,y=outer[0];first,last,a,arg,val,ok=inner[0]
        match=bool(t<n<first<last<j and a and a==src==out==x==y and any(z<t and q==a for z,q in pointers))
        argument=ok and arg==val==1
        output=bool(len(printed)==1 and first<printed[0]<last and ctx.stdout==(str(val)+'\n').encode())
    return dict(dispatch=match,argument=argument,printed=output)
