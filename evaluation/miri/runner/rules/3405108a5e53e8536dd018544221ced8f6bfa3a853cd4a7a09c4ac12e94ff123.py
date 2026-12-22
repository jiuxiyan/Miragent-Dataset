from v2trace import *
def evaluate(ctx,p):
    steps=[]
    for r,z,k,s in ctx.assigned(r'\(Transmute\)|^&\(\*_|::as_ref(?:\(|::)'):
        m=re.search(r'\(\*(_\d+)\)|(?:move |copy )(_\d+)',s)
        if not m:continue
        v=m[1]or m[2];ty=local(r,v)[0]or'';dest=local(z,k)[0]or''
        transmute='(Transmute)'in s
        if p['transmute'] and not transmute:continue
        if not ty.startswith(('*const ','*mut ','std::ptr::NonNull<')):continue
        if not dest.startswith(('&','std::option::Option<&')):continue
        a=ptr(r,v);b=ptr(z,k);left,off,content=lookup(r,a);right,end,seen=lookup(z,b)
        assigned=(dest=='&i32'or dest=='std::option::Option<&i32>')
        if not p['transmute']:assigned=assigned and ty=='*const i32'
        linked=bool(left and a and a==b and a%4==0 and (left,off)==(right,end))
        actual=integer(content,4,True);returned=integer(seen,4,True)
        intact=bool(linked and actual is not None and actual==returned)
        steps.append([assigned,linked,intact])
        ctx.note(r,source=[ty,a,left,off,actual],result=[dest,b,right,end,returned],cast=transmute)
    if ctx.kind=='entry':return dict(convert=bool(steps))
    return dict(types=bool(steps)and all(a[0]for a in steps),identity=bool(steps)and all(a[1]for a in steps),data=bool(steps)and all(a[2]for a in steps))

