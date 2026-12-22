from v2trace import *
def typ(r,k):return local(r,k)[0]or''
def coords(r,k):
    a=ptr(r,k)
    if a is None:return (None,None)
    key,off,b=lookup(r,a)
    return key,off
def content(r,cell,w=4,signed=True):
    key,offset=cell
    if key not in r['memory']or offset is None:return None
    return integer(r['memory'][key][-1][2*offset:],w,signed)
def firstlast(ctx,cell,w=4,signed=True):
    results=[]
    for r in ctx.rows:
        y=content(r,cell,w,signed)
        if y is not None:results.append(y)
    return (results[0],results[-1])if results else(None,None)
def visible(ctx,w=4,signed=True):
    roots=[];pointers=[];exposed=[];reads=[];writes=[];owners=[];derived=set();borrowed=[];active=[]
    for r in ctx.rows:
        z=ctx.after(r);s=r['step']
        if not z:continue
        m=re.match(r'(_\d+) = (.*)',s)
        k=m[1]if m else None;t=typ(z,k)
        origin=coords(z,k)if k and t.startswith(('&','*','std::ptr::NonNull','std::boxed::Box','core::ptr::NonNull'))else (None,None)
        if origin[0] and z['memory'][origin[0]][0]!='Machine(Global)':
            if t.startswith('std::boxed::Box')and '::new('in s:owners.append(origin)
            if t.startswith(('&','*')) and re.search(r'(?:[ui]'+str(w*8)+r'|Cell<[iu]'+str(w*8)+r'>)$',t):
                if origin not in roots:roots.append(origin)
                if t.startswith('*')and origin not in pointers:pointers.append(origin)
                if re.search(r'= copy \(_\d+\.\d+: &',s):derived.add((r['thread'],r['fn'],k))
        if re.search(r'::(?:borrow_mut|borrow)\(',s)and 'RefCell' in s:
            arg=re.search(r'\((?:move |copy )(_\d+)\)',s)
            if arg:
                cell=coords(r,arg[1]);pnt=coords(z,k)
                if pnt[0]and pnt[0]==cell[0]:borrowed.append(pnt)
        if 'PointerExposeProvenance' in s or re.search(r'::expose_provenance\(',s):
            p=re.search(r'(?:move |copy )(_\d+)',s)
            if p and num(z,k)==ptr(r,p[1])and coords(r,p[1])[0]:
                exposed.append(coords(r,p[1]));ctx.note(r,exposed=list(exposed[-1]),kind=typ(r,p[1]))
        # References returned by raw pointer as_ref are a separate operation. Inspect the actual referent.
        if re.search(r'::as_ref(?:::<[^>]+>)?\(',s) and k and ('Option<&'in t or t.startswith('&')):
            src=re.search(r'\((?:copy |move )(_\d+)\)',s)
            dest=coords(z,k)
            if src and dest[0]and dest==coords(r,src[1]) and re.search('[iu]'+str(w*8)+r'>?$',t):
                val=content(z,dest,w,signed)
                if val is not None:
                    reads.append((r['n'],dest,val,True,'reference'));ctx.note(r,returned_reference=list(dest),value=val)
        store=re.search(r'^\(\*(_\d+)\) = |::write(?:_unaligned)?(?:::<[^()]*>)?\((?:move |copy )(_\d+),',s)
        load=re.search(r' = (?:copy |move )\(\*(_\d+)\)|::(?:read|read_unaligned|clone|get|copied)(?:::<.*>)?\((?:move |copy )(_\d+)\)',s)
        for a in z['access']:
            if a[4]!=w or a[2]not in r['memory']or r['memory'][a[2]][0]=='Machine(Global)':continue
            cell=(a[2],a[3])
            if a[1]=='write'and (store or re.match(r'^_\d+ = (?:const |move |copy )',s)):
                if store:
                    var=store[1]or store[2]
                    if coords(r,var)!=cell:continue
                elif k is None or not re.fullmatch('[ui]'+str(w*8),t):continue
                x=content(z,cell,w,signed);before=content(r,cell,w,signed)
                if x is not None:
                    writes.append((r['n'],cell,x,bool(store),before));ctx.note(r,write=list(cell),payload=x,previous=before,indirect=bool(store))
            elif a[1]=='read'and load and k:
                var=load[1]or load[2];compare=(r['thread'],r['fn'],var)in derived
                if coords(r,var)!=cell:continue
                val=content(r,cell,w,signed);out=octets(z,k)
                if not out or val is None:continue
                if 'Option<'in t:
                    if integer(out,1)!=1:continue
                    out=out[2*w:]
                elif not re.fullmatch('[iu]'+str(w*8),t):continue
                actual=integer(out,w,signed)
                if actual is None:continue
                readmode='comparison'if compare else 'read'
                reads.append((r['n'],cell,actual,actual==val,readmode));ctx.note(r,load=list(cell),before=val,value=actual,path=readmode)
    return roots,pointers,exposed,reads,writes,owners,borrowed

def evaluate(ctx,p):
    count=p['arity'];fields=p['fields']
    collected=[];roots=[];copies={}
    def tuple_width(t):
        for name,w in (('u8',1),('u32',4)):
            if t.endswith('('+', '.join([name]*count)+')') and w in p['sizes']:return w
        return None
    for r in ctx.rows:
        z=ctx.after(r)
        if not z:continue
        s=r['step'];dest=re.match(r'(_\d+) = ',s);out=dest[1]if dest else None
        ty=typ(z,out)
        w=tuple_width(ty)
        if w and ty.startswith(('*','&')) and coords(z,out)[0]:
            root=coords(z,out)
            if (root,w)not in roots:roots.append((root,w))
        if w and ty.startswith('(')and '::read' in s:
            for a in z['access']:
                if a[1]=='read' and a[4]==w*count and a[2]in r['memory']:
                    h=(a[2],a[3]);data=r['memory'][a[2]][-1][2*a[3]:2*(a[3]+a[4])]
                    copies[r['thread'],r['fn'],out]=(h,w,data,octets(z,out))
        m=re.search(r'\((?:\(\*(_\d+)\)|(_\d+))\.(\d+): (u8|u32)\)',s)
        if m and ('PlaceMention('in s or out):
            var=m[1]or m[2];j=int(m[3]);w=tuple_width(typ(r,var))
            if not w:continue
            if m[1]:
                root=coords(r,var)
                if not root[0]:continue
                key,origin=root
                data=r['memory'][key][-1][2*origin:2*(origin+w*count)]
                copied=data
            else:
                source=copies.get((r['thread'],r['fn'],var))
                if not source:continue
                root,w,data,copied=source
            field=(root[0],root[1]+j*w);octet=data[2*j*w:2*(j+1)*w];result=integer(octet,w)
            bound=0<=j<count and len(data)==2*w*count and copied is not None and copied[:len(data)]==data and m[4]=='u'+str(w*8)
            if out and ty.startswith(('*','&')):bound=bound and coords(z,out)==field
            if out and ty==m[4]:bound=bound and result is not None and num(z,out)==result
            if root[0]in r['memory']:
                access=r['memory'][root[0]]
                bound=bound and root[1]+count*w<=access[1]and (access[2]+field[1])%w==0
            collected.append((root,j,w,bool(bound)))
            ctx.note(r,address=list(field),index=j,bytes=w,snapshot=octet,action='place'if not out else 'address'if ty.startswith(('*','&'))else 'value')
        elif '::read' in s and ty=='u8' and count==4:
            for a in z['access']:
                if a[1]!='read'or a[4]!=1:continue
                for root,w in roots:
                    if root[0]==a[2] and w==1 and 0<=a[3]-root[1]<4:
                        j=a[3]-root[1];ok=num(z,out)==content(r,(a[2],a[3]),1,False)
                        collected.append((root,j,w,ok));ctx.note(r,base=list(root),direct_byte=j,observed=num(z,out))
    if ctx.kind=='entry':return dict(projects=bool(collected))
    order=[e[1]for e in collected]
    same=bool(collected)and all(a[0]==collected[0][0]and a[2]==collected[0][2]for a in collected)
    ctx.note(ctx.rows[-1],fields=order,roots=[[list(x),w]for x,w in roots])
    return dict(indices=order==fields,origin=same and (not roots or roots[0][0]==collected[0][0]),layout=bool(collected)and all(a[3] for a in collected))
