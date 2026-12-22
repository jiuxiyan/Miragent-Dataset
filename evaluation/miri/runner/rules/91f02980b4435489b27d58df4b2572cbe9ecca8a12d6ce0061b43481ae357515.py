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
    w=p['width'];keys=[];access=[];empty=[];length=[];st=p['static']
    for r,z,k,s in ctx.assigned('.'):
        typout=typ(z,k);key=addr(local(z,k)[1])[1]
        if st and 'const <static(' in s and typout.endswith('[u8; 2]')and key:keys.append(key)
        if not st and typout==p['type'] and key and key in z['memory'] and key not in keys:
            keys.append(key)
        if not keys:continue
        root=keys[0]
        if typout=='&[i32]'and coords(z,k)==(root,0)and integer((octets(z,k)or'')[16:],8)==0:empty.append(r['n'])
        if ('::len('in s or 'PtrMetadata('in s) and typout=='usize':
            arg=re.search(r'(?:copy |move )(_\d+)',s)
            if arg and coords(r,arg[1])==(root,0)and num(z,k)==0 and integer((octets(r,arg[1])or'')[16:],8)==0:length.append(r['n'])
        if p['store']:continue
        read=re.search(r'::(?:read|read_unaligned)(?:::<.*?>)?\(|^(?:copy|move) (?:\(\*|_\d+\[)',s)
        if read and typout==p['element']:
            for a in z['access']:
                if a[1]=='read' and a[4]==w and a[2]in r['memory']:
                    cell=(a[2],a[3]);v=content(r,cell,w,w==4)
                    if a[2]in keys or a[2]==root or r['memory'][a[2]][0]!='Machine(Global)'and r['memory'][a[2]][1]==w*len(p['begin']):
                        access.append((r['n'],cell,num(z,k),num(z,k)==v));ctx.note(r,load=list(cell),source=v,result=num(z,k))
        if typout=='std::option::Option<&'+p['element']+'>'and '::as_ref' in s:
            cell=coords(z,k)
            if cell[0]:
                val=content(z,cell,w,w==4)
                access.append((r['n'],cell,val,val is not None));ctx.note(r,reference=list(cell),payload=val)
    if keys and p['store']:
        for r in ctx.rows:
            z=ctx.after(r)
            if not z or not re.search(r'^\(\*_\d+\) = |^_\d+\[_\d+\] = |::write(?:::<.*?>)?\(',r['step']):continue
            for a in z['access']:
                if a[1]=='write'and a[2]in r['memory']and a[4]==w:
                    cell=(a[2],a[3]);v=content(z,cell,w,True);u=content(r,cell,w,True)
                    access.append((r['n'],cell,v,u is not None));ctx.note(r,write=list(cell),previous=u,current=v)
    if ctx.kind=='entry':return dict(operation=bool(access and keys))
    if not keys or not access:return dict(target=False,source=False,observation=False)
    root=keys[0];loc=(root,p['pos']*w)
    selected=[a for a in access if a[1]==loc]
    good=bool(selected)
    if p['view']:good=good and bool(empty)and bool(length)and min(empty)<=min(length)<selected[0][0]
    data=[firstlast(ctx,(root,w*j),w,w==4)for j in range(len(p['begin']))]
    old=[a[0]for a in data];last=[a[1]for a in data]
    ctx.note(ctx.rows[-1],storage=root,first=old,last=last,lengths=length)
    return dict(target=good,source=old==p['begin'],observation=last==p['end']and all(a[2]==p['end'][p['pos']]and a[3]for a in selected))
