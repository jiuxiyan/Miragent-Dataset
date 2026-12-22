from v2trace import *
def evaluate(ctx,p):
    parts=[];state=[];made=[];boxed=[];ended=[];w=ctx.rows[0]['_word']
    target='std::boxed::Box<i32, MyAlloc>'
    for r,z,k,s in ctx.assigned(r'.'):
        n=r['n'];ty=local(z,k)[0]or'';b=octets(z,k)or'';args=re.findall(r'(?:copy |move )(_\d+)',s)
        if ty=='std::ptr::NonNull<i32>':
            a=ptr(z,k)
            if a and a%4==0:parts.append([n,a])
        if ty=='MyAlloc'and len(b)==4*w and '?'not in b:state.append([n,b])
        if ty=='MyBox<i32>'and 'MyBox::<'in s:
            made.append([n,b[:6*w]])
        if ty==target and ('(Transmute)'in s or '::from_raw_in('in s):
            src=[octets(r,v) for v in args]
            boxed.append([n,b[:6*w],src,'(Transmute)'in s])
        if '::forget::<'in s or '::ManuallyDrop::<'in s and '::new('in s:
            for v in args:
                if local(r,v)[0]==target:ended.append([n,(octets(r,v)or'')[:6*w],'held'])
    for f in ctx.calls:
        if '::deallocate'not in f['fn']or not ctx.ret(f):continue
        a=ptr(f,'_2');st=lookup(f,ptr(f,'_1'))[2]
        if st and a:ended.append([f['n'],a.to_bytes(w,'little').hex()+st[:4*w],'allocator'])
    linked=fields=close=False
    if len(made)==len(boxed)==1:
        n,old=made[0];j,b,src,transmute=boxed[0]
        raw=integer(old,w);before=old[2*w:];after=b[2*w:]
        linked=bool(n<j and raw and raw%4==0 and raw==integer(b,w) and any(t<n and x==raw for t,x in parts))
        fields=bool(len(before)==w*4 and '?'not in before and before==after and any(t<n and s==before for t,s in state))
        if transmute:fields=fields and bool(src and src[0]==old)
        else:fields=fields and len(src)==2 and src[-1]==before
        close=bool(len(ended)==1 and ended[0][0]>j and ended[0][1]==b)
    ctx.note(ctx.rows[-1],nonnull=parts,fields=state,custom=made,box=boxed,completion=ended)
    if ctx.kind=='entry':return dict(construct=bool(made and boxed))
    return dict(pointer=linked,allocator=fields,completion=close)

