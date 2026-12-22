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

def loans(ctx):
    frames=[]
    for r in ctx.calls:
        if r['fn']=='main' or not ctx.ret(r):continue
        for k in ('_1','_2'):
            if typ(r,k)=='&mut u32'and coords(r,k)[0]:
                key=coords(r,k)
                frames.append((r['n'],ctx.ret(r)['n'],key))
                ctx.note(r,argument=list(key),until=ctx.ret(r)['n'])
    return frames

def evaluate(ctx,p):
    frames=loans(ctx)
    arrays=[];writes=[];observed=[];containers=[]
    for r in ctx.rows:
        z=ctx.after(r);s=r['step']
        if not z:continue
        for k,(ty,v)in r['values'].items():
            key=addr(v)[1]
            if ty in ('std::cell::UnsafeCell<[u32; 2]>','[u32; 2]')and v.startswith('Left(')and key in r['memory'] and r['memory'][key][1]==8 and key not in arrays:
                arrays.append(key)
                if 'UnsafeCell<' in ty:containers.append(key)
        m=re.match(r'^(_\d+) = ',s);out=m[1]if m else None
        if out and '::as_ref'in s and 'Option<&'in typ(z,out):
            key,off=coords(z,out)
            if key in arrays:
                size=8 if '[u32; 2]'in typ(z,out)else 4
                b=content(z,(key,off),size,False)
                if b is not None:observed.append((r['n'],key,off,size,b,True))
        for a in z['access']:
            op,key,off,size=a[1:5]
            if key not in arrays or size not in (4,8)or key not in r['memory']:continue
            before=content(r,(key,off),size,False)
            if op=='write'and size==4 and re.search(r'^\(\*_\d+\)(?:\[_\d+\])? = |^_\d+\[_\d+\] = |::write(?:::<.*>)?\(',s):
                after=content(z,(key,off),size,False);writes.append((r['n'],key,off,before,after))
                ctx.note(r,allocation=key,offset=off,prior=before,after=after)
            if op=='read' and out and 'PartialEq>::eq('in s and size==8 and typ(z,out)=='bool':
                observed.append((r['n'],key,off,size,before,before is not None))
                ctx.note(r,actual_compare_operand=key,offset=off,width=size,observed=before)
            if op=='read'and out and typ(z,out)in ('[u32; 2]','u32')and re.search(r'::read| = (?:copy|move) \(\*| = (?:copy|move) _\d+\[',s):
                v=integer(octets(z,out),size)
                observed.append((r['n'],key,off,size,v,v==before))
                ctx.note(r,array=key,offset=off,width=size,result=v)
    if ctx.kind=='entry':return dict(used=bool(writes and observed))
    if not writes or not observed:return dict(same_object=False,post_view=False,final_state=False)
    n,key,o,u,v=writes[0];protected=[b for a,b,x in frames if x==(key,o)]
    release=max(protected or [n])
    valid=key==(containers or arrays)[0]and all(x==(key,o)for a,b,x in frames)and all(a[1]==key for a in writes)
    reads=[a for a in observed if a[0]>max(n,release)and a[1]==key]
    check=bool(reads)and all(a[5]for a in reads)
    for _,k,off,size,numv,ok in reads:
        if size==8:check=check and off==0 and numv==(33<<32)+41
        else:check=check and off in (0,4) and numv==(33 if off==4 else 41)
    end=[firstlast(ctx,(key,j),4,False)for j in (0,4)]
    ctx.note(ctx.rows[-1],current=key,first=[q[0]for q in end],after=[q[1]for q in end],view_end=release)
    return dict(same_object=valid,post_view=check,final_state=end==[(32,41),(33,33)]and [(j,k,l)for _,_,j,k,l in writes]==[(0,32,41)])
