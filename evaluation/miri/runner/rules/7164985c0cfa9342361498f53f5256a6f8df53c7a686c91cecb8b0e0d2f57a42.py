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
    alive=False
    if len(made)==len(boxed)==len(ended)==1:
        begin=made[0][0];address=integer(made[0][1],w);stop=ended[0][0]
        key,o,data=lookup(ctx.rows[begin],address)
        checkpoints=[r for r in ctx.rows[begin:stop+1] if r['fn']=='main'and key in r['memory']]
        dealloc=[r['n']for r in ctx.rows if any(e[1:3]==['deallocation',key]for e in r['access'])]
        live=lookup(ctx.rows[boxed[0][0]+1],address)
        alive=bool(key and begin<stop and o is not None and address%4==0 and integer(data,4,True)is not None
                   and live[:2]==(key,o) and checkpoints and all(integer(r['memory'][key][-1][2*o:],4,True)is not None for r in checkpoints)
                   and not any(begin<=n<=stop for n in dealloc))
        ctx.note(ctx.rows[begin],storage=[key,o,address,integer(data,4,True)],checked=len(checkpoints),end=stop,freed=dealloc)
    ctx.note(ctx.rows[-1],nonnull=parts,fields=state,custom=made,box=boxed,completion=ended)
    if ctx.kind=='entry':return dict(construct=bool(made and boxed))
    return dict(pointer=linked,allocator=fields,lifetime=alive,completion=close)

