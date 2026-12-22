from v2trace import *
def evaluate(ctx,p):
    must=p['require_forget'];w=ctx.rows[0]['_word']
    bases=[];casts=[];fields=[];uses=[];sent=[]
    for r,z,k,s in ctx.assigned(r'.'):
        n=r['n'];dest=local(z,k)[0]or'';a=ptr(z,k,w);key,off,data=lookup(z,a)
        args=re.findall(r'(?:copy |move )(_\d+)',s)
        if dest.startswith('&mut ') and key and a:
            bases.append([n,key,off,a,dest[5:]])
        t=re.fullmatch(r'std::boxed::Box<(.+)>',dest)
        if t and ('(Transmute)'in s or '::from_raw('in s) and args:
            v=args[0];b=ptr(r,v,w);old,ofs,prior=lookup(r,b)
            src=local(r,v)[0]or'';temps=[x for x in bases if x[0]<n and x[1:4]==[key,off,a]]
            mem=r['memory'].get(old)
            ref=src.startswith('&mut ') or ('::from_raw('in s and src.startswith('*mut ')and temps)
            link=bool(mem and ref and temps and (key,off,a)==(old,ofs,b) and a and mem[0]=='Stack')
            ty=t[1];size=4 if must else 1;raw=integer(data,size,must)
            correct=bool(link and raw is not None and raw==integer(prior,size,must)and
                         ((ty=='i32'and temps[-1][-1]=='i32'and raw==42 and a%4==0)if must else
                          (ty=='bool' and raw in (0,1) and temps[-1][-1]in ('bool','u8','i8') or
                           ty in ('u8','i8')and ty==temps[-1][-1])))
            casts.append([r,key,off,a,ty,link,correct,raw,size])
            ctx.note(r,conversion=[src,dest],location=[key,off,a],source=temps[-1:] or None,value=raw)
        if 'std::ptr::Unique<'in s and 'std::ptr::NonNull<'in s and dest.startswith(('*const ','*mut ')) and key:
            owners=re.findall(r'\((_+\d+)\.0:',s)
            if any((local(r,j)[0]or'').startswith('std::boxed::Box<')and ptr(r,j,w)==a for j in owners):
                fields.append([n,key,off,a,k])
        if '::forget::<'in s and args and (local(r,args[0])[0] or '').startswith('std::boxed::Box<'):
            v=args[0];b=ptr(r,v,w);owner,pos,prior=lookup(r,b)
            sent.append([n,owner,pos,b,local(r,v)[0],prior]);ctx.note(r,forget=[owner,pos,b])
        if '::deref('in s or re.search(r'::as_ref(?:::|\()',s):
            if not args or dest not in ('&bool','&u8','&i8') or not key:continue
            v=args[0];q=lookup(r,ptr(r,v,w))[2];t=local(r,v)[0]or''
            if 'Box<'in t and integer(q,w)==a:
                uses.append([n,key,off,a,dest[1:],integer(data,1),'box_ref'])
        m=re.search(r'^(?:copy |move |&)\(\*(_\d+)\)|::read(?:::<[^>]+>)?\((?:copy|move) (_\d+)',s)
        if m:
            v=m[1]or m[2];b=ptr(r,v,w);old,ofs,prior=lookup(r,b)
            if not old:continue
            linked=any(j<n and [owner,o,loc,d]==[old,ofs,b,v]for j,owner,o,loc,d in fields)
            linked=linked or any(j<n and [owner,o,loc]==[old,ofs,b] and how=='box_ref'for j,owner,o,loc,_,_,how in uses)
            if not linked:continue
            if s.startswith('&')and dest.startswith('&')and b==a and (key,off)==(old,ofs):
                uses.append([n,key,off,a,dest[1:],integer(data,1),'box_ref'])
            elif any(e[1:5]==['read',old,ofs,1]for e in z['access']):
                uses.append([n,old,ofs,b,dest,integer(octets(z,k),1),'load'])
    if ctx.kind=='entry':
        return dict(recast=bool(casts and (sent if must else uses)))
    results=[]
    for r,key,off,a,ty,link,correct,raw,size in casts:
        n=r['n'];position=[key,off,a]
        consumed=[x for x in sent if x[0]>n and x[1:4]==position and x[4]=='std::boxed::Box<'+ty+'>']
        reads=[x for x in uses if x[0]>n and x[1:4]==position and x[4]==ty and x[5]==raw]
        used=bool(consumed if must else reads)
        end=consumed[0][0] if consumed else (reads[-1][0]if reads else n)
        alive=bool(link and (not consumed or integer(consumed[0][5],size,must)==raw)
                   and all(key in t['memory'] and t['memory'][key][0]=='Stack'and
                           integer(t['memory'][key][-1][2*off:],size,must)==raw
                           for t in ctx.rows[n:end+1] if t['fn']==r['fn'] and t['depth']==r['depth'])
                   and not any(a[1]=='deallocation'and a[2]==key for t in ctx.rows[n:end+1]for a in t['access']))
        ctx.note(r,steps=reads,handed=[x[0]for x in consumed],alive=alive)
        results.append([link,correct,used,alive])
    return {k:bool(results)and all(a[j]for a in results)for j,k in enumerate(['source','payload','use_owner','lifetime'])}
