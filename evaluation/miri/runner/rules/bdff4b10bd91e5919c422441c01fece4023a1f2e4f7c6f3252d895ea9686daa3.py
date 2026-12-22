from v2trace import *
def evaluate(ctx,p):
    returns=p['returns'];casts=[];invokes=[]
    for r,z,k,s in ctx.assigned(r'\(Transmute\)|^(?:move |copy )?_\d+\('):
        args=re.findall(r'(?:move|copy) (_\d+)',s)
        if not args:continue
        src=local(r,args[0])[0] or ''
        if '(Transmute)'in s and 'fn('in src:
            a=ptr(r,args[0]);b=ptr(z,k)
            if a and a==b:casts.append([r['n'],a,re.sub(r"for<'.+?> |'[_a-z0-9]+ ",'',src),local(z,k)[0]])
            continue
        if r['fn']!='main'or not src.startswith('fn('):continue
        pointer=ptr(r,args[0]);used=[o for o in casts if o[1]==pointer and o[3]==src]
        if not used:continue
        f=ctx.rows[r['n']+1]
        if f['n']>=z['n'] or f['pc']!='bb0[0]':continue
        end=ctx.ret(f)
        if not end or end['n']>=z['n']:continue
        if returns:
            one=end;left='_0';two=z;right=k
            ok=used[-1][2:] == ['fn() -> *const i32','fn() -> &i32']and len(args)==1
        else:
            if len(args)!=2:continue
            one=r;left=args[1];two=f;right='_1'
            ok=used[-1][2:]==['fn(&i32)','fn(*const i32)']and local(end,'_0')[0]=='()'
        old=ptr(one,left);received=ptr(two,right)
        key,off,data=lookup(one,old);tag,j,visible=lookup(two,received)
        types=[local(one,left)[0],local(two,right)[0]]
        actual=integer(data,4,True);observed=integer(visible,4,True)
        valid=bool(old and old==received and old%4==0 and key and (key,off)==(tag,j)and actual is not None and observed==actual)
        lifetime=bool(valid and (not returns or two['memory'][tag][0]=='Machine(Global)' or (two['memory'][tag][0]=='Machine(Rust)'and not any(e[1:3]==['deallocation',tag]for e in ctx.access))))
        invokes.append([ok and f['fn']=='main::f' and types==['*const i32','&i32'],valid,lifetime])
        ctx.note(r,cast=used[-1],callee=f['fn'],direction=types,source=[old,key,off,actual],destination=[received,tag,j,observed],lifetime=lifetime)
    if ctx.kind=='entry':return dict(dispatch=bool(invokes))
    return dict(direction=bool(invokes)and all(v[0]for v in invokes),object=bool(invokes)and all(v[1]for v in invokes),lifetime=bool(invokes)and all(v[2]for v in invokes))

