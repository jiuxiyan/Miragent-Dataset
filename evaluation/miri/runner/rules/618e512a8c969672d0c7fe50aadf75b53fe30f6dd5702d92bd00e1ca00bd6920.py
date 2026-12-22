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
    sources=[];reads=[];writes=[]
    for r in ctx.rows:
        z=ctx.after(r);s=r['step']
        if not z:continue
        for k,(t,v) in r['values'].items():
            if t=='[u8; 16]'and v.startswith('Left('):
                a=addr(v)[1]
                if a in r['memory']and a not in sources:sources.append(a)
        if not sources:continue
        a=sources[0]
        m=re.match(r'^(_\d+) = ',s);k=m[1]if m else None
        if '::as_ref'in s and k and 'Option<&u8>'in typ(z,k):
            key,o=coords(z,k)
            if key==a:reads.append((r['n'],o,content(z,(a,o),1,False)));ctx.note(r,via_option=list(reads[-1]))
        for x in z['access']:
            if x[2]!=a or x[4]!=1:continue
            offset=x[3]
            if x[1]=='read'and k and typ(z,k)=='u8'and re.search(r' = (copy|move) \(\*| = (copy|move) _\d+\[|::read',s):
                reads.append((r['n'],offset,num(z,k)));ctx.note(r,loaded=list(reads[-1]))
            if x[1]=='write' and a in r['memory']and a in z['memory'] and ('::write' in s or re.match(r'^(?:\(\*_\d+\)|_\d+)(?:\[_\d+\])? = ',s)):
                q=(a,offset);writes.append((r['n'],offset,content(r,q,1,False),content(z,q,1,False)));ctx.note(r,updated=list(writes[-1]))
    if ctx.kind=='entry':return dict(byte_access=bool(reads and writes))
    if not sources or not writes:return dict(interval=False,released_view=False,unaffected=False)
    a=sources[0];area={3,4,5}
    edges={j:[(u,v)for _,x,u,v in writes if x==j] for j in area}
    bounds=edges=={3:[(0,1)],4:[(0,1),(1,1)],5:[(0,1),(1,1),(1,2)]}
    mid=len(writes)>=4 and {x for n,x,v in reads if writes[2][0]<n<writes[3][0]and v==1}==area
    expected=[0,0,0,1,1,2]+[0]*10
    memory=[firstlast(ctx,(a,o),1,False)for o in range(16)]
    ctx.note(ctx.rows[-1],data=a,before=[q[0]for q in memory],after=[q[1]for q in memory])
    return dict(interval=bounds,released_view=mid,unaffected=all(x in area for _,x,_,_ in writes)and memory==[(0,v)for v in expected])
