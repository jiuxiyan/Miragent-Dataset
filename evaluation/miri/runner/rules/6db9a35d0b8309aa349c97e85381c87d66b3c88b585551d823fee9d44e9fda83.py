from v2trace import *
def layout(r,k):
    raw=octets(r,k);w=r['_word']
    if not raw or local(r,k)[0]!='std::alloc::Layout':return None
    return [integer(raw[2*w:],w),integer(raw,w)]
def operands(r):
    return re.findall(r'(?:move |copy )(_\d+)',r['step'])
def evaluate(ctx,p):
    starts=[];growth=[];released={};reads=[];checked=[];valid=True
    scopes=[];delegations=[]
    for r in ctx.rows:
        s=r['step'];z=ctx.after(r);ix=r['n'];w=r['_word']
        if not z:continue
        args=operands(r)
        ls=[layout(r,k)for k in args if local(r,k)[0]=='std::alloc::Layout']
        for _,kind,key,off,width,*_ in z['access']:
            if kind=='deallocation':
                if key not in r['memory']or not r['memory'][key][0]in('Machine(Rust)','Machine(C)'):continue
                addr0=r['memory'][key][2]
                pointers=[ptr(r,v,w)for v in args if (local(r,v)[0] or '').startswith(('*mut ','std::ptr::NonNull<'))]
                free=re.search('::(?:dealloc|deallocate|grow|realloc)\\(',s)
                if free:
                    valid=valid and addr0 in pointers and bool(ls) and (('::System as 'in s)==(r['memory'][key][0]=='Machine(C)'))
                released.setdefault(key,[]).append([ix,off,width,ls[0] if ls else None])
            if kind=='read' and off==0 and width==1 and key in r['memory']:
                if '::read'in s or re.search(r'= (?:move |copy )?\(\*_\d+\)|::copied\(',s):
                    reads.append([ix,key,integer(r['memory'][key][-1],1)])
        m=re.match(r'(_\d+) = (.*)',s)
        if not m:continue
        v=m[1];a=ptr(z,v,w);key,offset,raw=lookup(z,a)
        if args and ('::is_null('in s and num(z,v)==0 or 'NonNull' in s and '::new('in s and a==ptr(r,args[0],w)):
            checked.append([ix,lookup(r,ptr(r,args[0],w))[0]])
        box='::boxed::Box::<'in s and '::new('in s
        op=re.search(r'::(alloc|alloc_zeroed|allocate|allocate_zeroed|realloc|grow)\(',s)
        if not (box or op):continue
        if not key or offset!=0:valid=False;continue
        mem=z['memory'][key];origin=mem[0];size=mem[1]
        if origin not in('Machine(Rust)','Machine(C)'):valid=False;continue
        parent=next((o for o in scopes if o[0]<ix<o[1]and o[2]==key),None)
        if parent:
            # A delegated request returns the same *allocation*, not just the same numeric address.
            delegations.append([parent[0],ix,key,ls])
            if '::System as 'in s:valid=valid and origin=='Machine(C)'
            continue
        scopes.append([ix,z['n'],key])
        if not box:
            via_system='::System as ' in s
            if not via_system and origin=='Machine(C)':
                for q in ctx.rows[ix+1:z['n']]:
                    match=re.match(r'(_\d+) = <std::alloc::System as .*>::(?:alloc|allocate|realloc|grow)\(',q['step'])
                    done=ctx.after(q)
                    if match and done and done['n']<=z['n']and lookup(done,ptr(done,match[1],w))[0]==key:
                        via_system=True;break
            valid=valid and (via_system==(origin=='Machine(C)'))
        if box or op[1] not in ('grow','realloc'):
            spec=[1,1]if box and '::Box::<u8>'in s else ls[0] if ls else None
            starts.append([ix,key,origin,size,spec,box or op[1].startswith('allocate')])
        else:
            oldvars=[v0 for v0 in args if (local(r,v0)[0] or '').startswith(('*mut ','std::ptr::NonNull<'))]
            old,off,b=lookup(r,ptr(r,oldvars[0],w)) if oldvars else (None,None,None)
            if op[1]=='grow':new=ls[1]if len(ls)>1 else None
            else:
                expr=s.split('(',1)[1].split(')',1)[0].split(',')[-1]
                new=[opval(r,expr)[1],ls[0][1]if ls else None]
            growth.append([ix,old,off,ls[0] if ls else None,key,origin,size,new,(b or '')[:2],raw[:2],op[1]=='grow'])
    def freed(key,sz,spec,after):
        e=released.get(key,[])
        return bool(len(e)==1 and e[0][0]>after and e[0][1:3]==[0,sz]and (e[0][3] is None or e[0][3]==spec)and [x[1]for x in ctx.access if x[2]==key].count('deallocation')==1)
    one=len(starts)==1
    good=bool(starts)and (one or p['multiple'])and all(mem in ('Machine(Rust)','Machine(C)')and sz==1 and spec==[1,1]for n,key,mem,sz,spec,safe in starts)
    active=bool(starts)and bool(released)
    clean=valid and all(freed(key,sz,spec,n)for n,key,mem,sz,spec,safe in starts)
    kept=False;observed=False
    if p['grow']:
        active=active and bool(growth)
        clean=clean and one and len(growth)==1
        if one and len(growth)==1:
            n,first,mem,sz,spec,safe=starts[0];at,old,off,prior,key,region,size,new,b,a,nonnull=growth[0]
            clean=clean and n<at and first==old and off==0 and at<=released[old][0][0]<ctx.after(ctx.rows[at])['n'] and prior==spec and old!=key and region==mem
            clean=clean and size>0 and bool(new)and new[0]==size and new[1]==1 and freed(key,size,new,at)
            kept=bool(b and a and a==b)
            if p['read']:
                actual=[x for x in reads if x[0]>at and x[1]==key]
                active=active and bool(reads)
                observed=bool(actual)and actual[0][2]is not None and (b=='??'or integer(b,1)==actual[0][2])
                observed=observed and (safe or any(n<j<at and k==old for j,k in checked))and (nonnull or any(at<j<actual[0][0] and k==key for j,k in checked))
    else:clean=clean and not growth
    ctx.note(ctx.rows[-1],blocks=starts,resize=growth,forwarded=delegations,freed=[[k,v]for k,v in released.items()],readback=reads,null_checks=checked)
    if ctx.kind=='entry':return dict(operations=active)
    out=dict(initial=good,ownership=clean)
    if p['grow']:out['prefix']=kept
    if p['read']:out['loaded']=observed
    return out

