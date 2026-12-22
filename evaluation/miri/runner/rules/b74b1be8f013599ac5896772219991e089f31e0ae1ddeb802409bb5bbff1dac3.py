from v2trace import *
def copies(s):
    return bool(re.search(r'(?:^copy_nonoverlapping\(|::(?:copy(?:_to|_from)?(?:_nonoverlapping)?|copy_within|copy_from_slice|clone_from_slice|clone_from|extend_from_slice)(?:::<.*>)?\()',s))
def stores(s):
    return bool(re.match(r'^(?:\(\*_\d+\)|_\d+\[_\d+\]) = ',s) or re.search(r'::write(?:_unaligned)?(?:::<.*>)?\(',s))
def locs(s):
    return re.findall(r'(?:move |copy )(_\d+)',s)
def zero(ctx):
    observed=[];extents=[];effects=[]
    for r in ctx.rows:
        s=r['step'];z=ctx.after(r)
        if not z or not copies(s):continue
        loc=locs(s)
        addresses=[ptr(r,x)for x in loc if 'u16'in (local(r,x)[0]or'') and (local(r,x)[0]or'').startswith(('&','*'))]
        if not addresses:continue
        owners=[lookup(r,x)[0]for x in addresses]
        k=owners[0];m=r['memory'].get(k)
        if not m or m[1]<2:continue
        length=None
        match=re.search(r'(?:count = |, )(const \d+_usize|(?:move |copy )_\d+)\)(?: -> .*)?$',s)
        if match:
            t,val=opval(r,match[1])
            if t=='usize':length=val
        if 'copy_within' in s:
            if len(loc)>=2:
                b=octets(r,loc[1])
                if b and len(b)==32:length=integer(b[16:],8)-integer(b,8)
        if '_from_slice' in s:
            lens=[integer(octets(r,v)[16:],8)for v in loc if '[u16]'in local(r,v)[0]and octets(r,v)]
            if len(lens)==2 and lens[0]==lens[1]:length=lens[0]
        if 'clone_from('in s and any('[u16; 0]' in local(r,k)[0] for k in loc):length=0
        aligned=all(a is not None and a%2==0 for a in addresses)
        writes=[a for a in z['access']if a[1]=='write'and a[2]in owners and a[4]>0]
        observed.append(True);extents.append(aligned and length==0)
        later=[v['memory'][k][-1]for v in ctx.rows[z['n']:]if k in v['memory']]
        effects.append(not writes and bool(later)and all(last==m[-1]for last in later))
        ctx.note(r,operation=s,locations=addresses,allocations=owners,count=length,initial=m[-1],writes=writes,unchanged=effects[-1])
    return bool(observed),bool(extents) and all(extents),bool(effects) and all(effects)
def pair(ctx,p):
    loads=[];stores_seen=[];images={};last={};signals=[];extra=[]
    w=p['width'];need=w*p['count']
    for r in ctx.rows:
        for k,m in r['memory'].items():
            if m[1]>=need and '?' not in m[-1][:need*2]:
                images.setdefault(k,m[-1]);last[k]=m[-1]
        z=ctx.after(r);s=r['step']
        if not z:continue
        cp=copies(s);dst=stores(s)
        load=bool(re.search(r'::read(?:_unaligned)?(?:::<.*>)?\(|= (?:move |copy )?(?:\(\*_\d+\)|_\d+\[_\d+\])',s))
        if not (load or cp or dst):continue
        accesses=[a for a in z['access'] if a[1]in('read','write')and a[4]>0]
        if cp or dst:signals.append(r['n'])
        for _,op,k,o,b,addr,*rest in accesses:
            m=r['memory'].get(k)or z['memory'].get(k)
            if not m or m[1]<need or b not in (w,need):continue
            if w==4 and m[0]=='Machine(Rust)' and 'extend_from_slice'in s:
                obj=next((octets(z,x)for x,(ty,_)in z['values'].items()if ty in ('std::vec::Vec<i32>','alloc::vec::Vec<i32>')),None)
                if not obj or integer(obj[16:],8)!=m[2] or integer(obj[32:],8)!=1:continue
            if op=='read'and (cp or load):loads.append([r['n'],k,o,b])
            if op=='write'and (cp or dst):
                stores_seen.append([r['n'],k,o,b])
                if dst and w==4:
                    v=re.search(r'(?:= |, )((?:copy |move )_\d+|const -?\d+_i32)\)?(?: -> .*)?$',s)
                    if v:
                        ty,val=opval(r,v[1])
                        if ty=='i32'and val is not None:
                            extra.append([r['n'],k,o,val.to_bytes(4,'little',signed=True).hex()])
        ctx.note(r,op=s,access=accesses)
    if w==4:
        live=bool(stores_seen and signals)
        for step,dest,off,b in stores_seen:
            if dest not in last:continue
            before=images.get(dest);after=last[dest]
            wanted=[(images[src][o*2:o*2+8],src)for n,src,o,b in loads if src in images and n<=step and src!=dest and b==4]
            wanted.extend((v,None)for n,k,o,v in extra if n==step and k==dest and o==off)
            if not wanted:continue
            out,src=wanted[-1];exact=bool(b==4 and len(out)==8 and off+4<=len(after)//2)
            keep=before is None or before[:off*2]==after[:off*2]and before[off*2+8:]==after[off*2+8:]
            correct=after[off*2:off*2+8]==out and (src is None or images[src]==last.get(src))and keep
            ctx.note(ctx.rows[step],source=src,target=dest,offset=off,expected=out,actual=after)
            return live,exact,correct
        return live,False,False
    for dest,initial in images.items():
        writes=[(o,b)for n,k,o,b in stores_seen if dest==k]
        reads=[(o,b)for n,k,o,b in loads if dest==k]
        if not writes or not reads:continue
        observed=set(j for o,b in writes for j in range(o,o+b))
        origin=set(j for o,b in reads for j in range(o,o+b))
        source=min(origin);d=min(observed)
        extent=len(observed)==len(origin)==need and d!=source and source+need<=len(initial)//2 and d+need<=len(initial)//2 and max(origin)-source+1==max(observed)-d+1==need
        expected=initial[:2*d]+initial[2*source:2*(source+need)]+initial[2*(d+need):]
        actual=last[dest];ctx.note(ctx.rows[signals[0]],allocation=dest,src=sorted(origin),dst=sorted(observed),before=initial,actual=actual,want=expected)
        return True,extent,expected==actual
    return False,False,False
def evaluate(ctx,p):
    live,exact,good=zero(ctx)if p['count']==0 else pair(ctx,p)
    if ctx.kind=='entry':return dict(transfer=live)
    return dict(extent=exact,contents=good)
