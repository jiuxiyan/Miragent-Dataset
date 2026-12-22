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
            if src and dest[0]and dest==coords(r,src[1]) and re.search('[iu]'+str(w*8)+r'>{0,2}$',t):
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
                elif not re.fullmatch('[iu]'+str(w*8),t)and t!='std::cell::Cell<i32>':continue
                actual=integer(out,w,signed)
                if actual is None:continue
                readmode='comparison'if compare else 'read'
                reads.append((r['n'],cell,actual,actual==val,readmode));ctx.note(r,load=list(cell),before=val,value=actual,path=readmode)
    return roots,pointers,exposed,reads,writes,owners,borrowed

def evaluate(ctx,p):
    w=p['width'];roots,ptrs,exp,reads,writes,_,_=visible(ctx,w,w==4)
    sources=exp if p['exposed']else roots
    x=sources[0]if sources else None
    rr=[a for a in reads if a[4]!='comparison']
    ww=[a for a in writes if a[3]]
    n=p['loads'];d=p['writes']
    if ctx.kind=='entry':
        return dict(actual=bool(sources) and (not n or bool(rr))and (not d or bool(ww)))
    if not x:return dict(single_origin=False,sequence=False,final_state=False)
    on=[r for r in rr if r[1]==x]
    targets=[a for a in ww if a[1]==x]
    same=(len(on)>=1 or not n) and (not d or bool(targets)) and all(a[1]==x for a in ww)
    if p['exposed']:same=same and x in ptrs
    if p['needs_cell']:same=same and all(a[1]==x for a in rr) and any('Cell<i32>'in local(r,k)[0]and coords(r,k)==x for r in ctx.rows for k in r['values']if local(r,k)[0])
    before,after=firstlast(ctx,x,w,w==4)
    ctx.note(ctx.rows[-1],allocation=list(x),start=before,finish=after,loads=[a[2] for a in on],stores=[a[2]for a in targets])
    correct=(p['start']is None or before==p['start'])and len(on)>=n and all(a[3]for a in on)
    if n and not d:correct=correct and all(a[2]==p['finish']for a in on)
    got=[a[2]for a in targets]
    if p['collapse']:correct=correct and got in (d,d*2)
    else:correct=correct and got==d
    if p['pre']:
        last=-1
        for j,a in enumerate(targets):
            prev=d[j-1]if j else before
            correct=correct and a[4]==prev and any(last<r[0]<a[0] and r[2]==prev for r in on)
            last=a[0]
    if p['post']:correct=correct and bool(targets)and any(r[0]>targets[-1][0] and r[2]==p['finish']for r in on)
    return dict(single_origin=same,sequence=correct,final_state=after==p['finish'])
