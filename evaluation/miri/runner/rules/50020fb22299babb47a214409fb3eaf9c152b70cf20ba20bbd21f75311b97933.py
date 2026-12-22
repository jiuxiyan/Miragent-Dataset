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
    roots,ptrs,exposed,reads,writes,boxes,loans=visible(ctx)
    kind=p['basis']
    if kind=='refcell':options=loans
    elif kind=='exposure':options=exposed
    elif kind=='box':options=boxes
    elif kind=='pointer':options=ptrs
    else:options=roots
    owner=options[0]if options else None
    selected=[e for e in reads if e[4]!='comparison'or p['compare']]
    if kind=='pointer'and p['only_raw']:
        selected=[e for e in selected if e[1]in ptrs]
    stored=[e for e in writes if e[3]or p['assignment']]
    if ctx.kind=='entry':
        return dict(accesses=bool(options)and bool(selected)and (bool(stored)or not p['writes']))
    if not owner:return dict(object_link=False,read_values=False,writeback=False)
    on=[e for e in selected if e[1]==owner];done=[e for e in stored if e[1]==owner]
    if p['compare']:
        selected=[e for e in selected if e[4]!='comparison'or e[1]==owner or e[1]in ptrs or e[1]in loans]
    same=bool(on)and all(e[1]==owner for e in selected)and all(e[1]==owner for e in stored)
    first,latest=firstlast(ctx,owner)
    ctx.note(ctx.rows[-1],root=list(owner),before=first,after=latest,returned=[e[2]for e in on],applied=[e[2]for e in done])
    good=bool(on)and all(e[3]for e in on)
    if p['initial']is not None:good=good and first==p['initial']
    if p['required']is not None:good=good and all(e[2]in p['required']for e in on)
    if p['bracket']:
        good=good and bool(done)and any(e[0]<done[0][0]and e[2]==first for e in on)and any(e[0]>done[-1][0]and e[2]==latest for e in on)
    if p['twice']:good=good and len(on)>=2
    if p['ordered']and done:good=good and any(e[0]<done[-1][0] for e in on)
    wb=bool(owner)and latest==p['final']
    if p['writes']:wb=wb and [e[2]for e in done]==p['writes']
    if kind=='box':wb=wb and sum(a[1]=='deallocation'and a[2]==owner[0]for a in ctx.access)==1
    return dict(object_link=same,read_values=good,writeback=wb)
