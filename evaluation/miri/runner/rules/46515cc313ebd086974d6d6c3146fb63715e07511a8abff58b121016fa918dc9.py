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
    expanded=ctx.slot==p['additional']
    roots,_,_,_,ww,_,_=visible(ctx,1,False)
    writes=[(n,ctx.rows[n]['thread'],q,v,before)for n,q,v,indirect,before in ww if indirect]
    work=[];joins=[];spawn=[];borrow=[];interior=[]
    for r in ctx.calls:
        if not ctx.ret(r):continue
        thread=r['thread']
        if thread and thread not in work:work.append(thread)
        t=typ(r,'_1')
        if t not in ('&mut u8','&std::cell::Cell<()>','&mut std::cell::Cell<()>'):continue
        a=coords(r,'_1');event=(r['n'],ctx.ret(r)['n'],thread,a)
        (borrow if t=='&mut u8'else interior).append(event)
        ctx.note(r,role=t,thread=thread,object=list(a),start=event[0],end=event[1])
    for r in ctx.find(r'::(?:spawn|spawn_scoped|join)(?:::<.*>)?\('):
        if not ctx.after(r):continue
        if '::join('in r['step']:joins.append(ctx.after(r)['n'])
        else:spawn.append(r['n'])
    grouped=p['interior']
    active=bool(borrow and work and joins and spawn and writes and writes[-1][1]in work)
    if grouped:active=active and bool(interior)and len(work)>=2 and len(writes)>=2
    else:active=active and len(borrow)>=2 and borrow[0][2]!=borrow[-1][2]
    linked=ordered=effect=False
    if active:
        begin,end,tx,source=borrow[0]
        first,last=firstlast(ctx,source,1,False)
        target=interior[-1]if grouped else borrow[-1]
        b,e,ty,q=target
        linked=q==source and q[0]is not None and all(x[2]==source for x in writes)
        payload=[x[3]for x in writes];expected=([42,64,13]if expanded else[42,13])if grouped else[2]
        ordered=tx!=ty and ty in work and writes[-1][1]==ty and max(joins)>max(e,writes[-1][0]) and min(spawn)<writes[-1][0]
        if grouped:
            ordered=ordered and all(x[1]==tx and begin<x[0]<end for x in writes[:-1])and max(e,end)<writes[-1][0]
        else:ordered=ordered and end<b<writes[-1][0]<e
        effect=first==0 and last==expected[-1]and payload==expected and [x[4]for x in writes]==[0]+expected[:-1]
        ctx.note(ctx.rows[-1],workers=work,start=first,after=last,writes=payload,reader=tx,writer=ty,waits=joins,ordered=ordered)
    if ctx.kind=='entry':
        revision=not grouped or ((linked and ordered and effect)if expanded else len(writes)==2)
        return dict(participate=bool(active and revision))
    return dict(shared=linked,protected=ordered,contents=effect)
