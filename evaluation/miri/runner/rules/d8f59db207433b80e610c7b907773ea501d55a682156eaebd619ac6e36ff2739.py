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
    hits=[];storage=[];derived=set()
    for r,z,k,s in ctx.assigned('.'):
        ty=typ(z,k)
        if '::new('in s and ty.startswith('std::boxed::Box<'):
            q=coords(z,k)
            if q[0]:storage.append(q)
        if re.search(r'^copy \(_\d+\.\d+: &',s):derived.add((r['thread'],r['fn'],k))
        direct=re.search(r'^(?:copy|move) \(\*(_\d+)\)|::(?:read|read_unaligned|as_ref)(?:::<.*>)?\((?:move |copy )(_\d+)\)',s)
        view=re.match(r'^&\(\*(_\d+)\)',s) if p['reference']else None
        if not direct and not view:continue
        arg=(direct[1]or direct[2])if direct else view[1]
        argty=typ(r,arg)
        if (r['thread'],r['fn'],arg)in derived:continue
        ts=re.fullmatch(r'(?:\*(?:mut|const) |&(?:mut )?)([iu](?:8|16|32|64|size))',argty)
        if not ts:continue
        t=ts[1];w=r['_word']if 'size'in t else int(t[1:])//8
        x=ptr(r,arg);a=coords(r,arg)
        if not a[0] and x is not None:a=lookup(z,x)[:2]
        if not a[0]:continue
        key,offset=a
        raw=content(r if key in r['memory'] else z,a,w,t[0]=='i')
        ref=bool(view or '::as_ref'in s)
        if ref:
            if a!=coords(z,k) or not (ty=='&'+t or ty=='std::option::Option<&'+t+'>'):continue
            val=content(z,a,w,t[0]=='i')
        else:
            if ty!=t or not any(u[1:5]==['read',key,offset,w]for u in z['access']):continue
            val=num(z,k)
        if raw is None or val is None:continue
        hits.append((r['n'],a,t,val,raw,ref))
        ctx.note(r,where=list(a),type=t,payload=raw,observed=val,borrow=ref)
    if ctx.kind=='entry':return dict(active=bool(hits))
    answer=dict(source=False,data=False)
    if p['output']:answer['emit']=False
    if not hits:return answer
    n,a,t,val,expected,ref=hits[0]
    aligned=t==p['word']
    if p['owner']and storage:
        aligned=aligned and a==storage[0]and sum(x[1]=='deallocation'and x[2]==a[0]for x in ctx.access)==1
    answer['source']=aligned
    answer['data']=expected==val and (p['value']is None or val==p['value'])and all(b[3]==b[4]for b in hits if b[1]==a)
    if p['output']:
        text=ctx.stderr.decode('utf-8','replace') if isinstance(ctx.stderr,bytes) else str(ctx.stderr)
        vals=re.findall(r'(?:^|\s)=\s*(\d+)\s*$',text,re.M)
        answer['emit']=bool(vals)and int(vals[-1])==val
        ctx.note(ctx.rows[-1],debug_values=vals)
    return answer
