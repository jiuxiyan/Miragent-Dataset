from v2trace import *
def region(ctx,p):
    block=[];data={};byvalue={};events=[];packed_bytes={}
    for r,z,k,s in ctx.assigned(r'.'):
        args=re.findall(r'(?:move|copy) (_\d+)',s);n=r['n'];w=r['_word'];ty=local(z,k)[0]
        a=ptr(z,k,w);key,o,b=lookup(z,a)
        if re.search(r'::(?:alloc|alloc_zeroed|allocate|allocate_zeroed)\(',s) or '::Box::<' in s and '::new('in s:
            ls=[octets(r,x)for x in args if local(r,x)[0]=='std::alloc::Layout']
            spec=([integer(ls[0],w),integer(ls[0][w*2:],w)]if ls else[8,16]if 'Box::<[u64; 2]>'in s else None)
            if key and o==0 and key not in data:
                block.append(key);data[key]=dict(start=n,layout=spec,mode=z['memory'][key][0],base=a,size=z['memory'][key][1],slices=[],writes=[],compared=[],free=[],loaded=[],complete=True)
        if ty=='&[u8]'and key in data:
            data[key]['slices'].append([n,o,integer((octets(z,k)or'')[2*w:],w)])
        if ty=='std::cmp::Ordering'and '::cmp('in s and len(args)==2:
            refs=[lookup(r,ptr(r,v,w))[:2]for v in args];lens=[integer((octets(r,v)or'')[2*w:],w)for v in args]
            parent=refs[0][0]
            if parent in data and refs[1][0]==parent:
                raw=r['memory'][parent][-1];ok='?'not in raw and len(raw)==32
                order=(1 if raw[:16]>raw[16:]else 255 if raw[:16]<raw[16:]else 0)if ok else None
                ranges=[[e[3],e[4]]for e in z['access']if e[1:3]==['read',parent]]
                full=all(any(q<=t<q+size for q,size in ranges)for t in (0,8))
                data[parent]['compared'].append([n,[a[1]for a in refs],lens,num(z,k),order,full])
        if 'Option<&u8> as std::cmp::PartialEq>::' in s and ty=='bool' and len(args)==2 and re.search(r'::(?:ne|eq)\(',s):
            fields=[lookup(r,ptr(r,v,w))for v in args]
            links=[lookup(r,integer(x[2],w))for x in fields]
            owner=links[0][0]
            if owner in data and links[1][0]==owner:
                x,y=[integer(t[2],1)for t in links]
                hooks=all(any(e[1:5]==['read',key,off,size]for e in z['access']) for seq,size in [(fields,w),(links,1)]for key,off,_ in seq)
                ok=bool(hooks and x is not None and y is not None and num(z,k)==int(x!=y if '::ne('in s else x==y))
                data[owner]['loaded'].append([n,links[0][1],links[1][1],x,y,ok])
        # Track both bytes through a compiler tuple and its field projections.
        # Clear stale origins on overwrites, including the next loop iteration.
        saved=None
        if ty=='u8' and re.fullmatch(r'(?:move|copy) _\d+',s) and args[0] in byvalue:
            saved=byvalue[args[0]]
        field=re.fullmatch(r'(?:move|copy) \((_(?:\d+))\.([01]): u8\)',s)
        if ty=='u8' and field and field[1] in packed_bytes:
            saved=packed_bytes[field[1]][int(field[2])]
        byvalue.pop(k,None);packed_bytes.pop(k,None)
        if saved and num(z,k)==saved[2]:byvalue[k]=saved
        if ty=='(u8, u8)' and s.startswith('(') and len(args)==2 and all(j in byvalue for j in args):
            vals=[byvalue[j] for j in args]
            if octets(z,k)==bytes(x[2] for x in vals).hex():packed_bytes[k]=vals
        if ty=='u8'and ('::read'in s or re.search(r'^(?:copy|move) \(\*',s)):
            for e in z['access']:
                if e[1]=='read'and e[2]in data and e[4]==1:
                    byvalue[k]=[e[2],e[3],num(z,k),n]
        if s.startswith(('Ne(','Eq(')) and len(args)==2 and all(v in byvalue for v in args):
            l,h=[byvalue[v]for v in args]
            if l[0]==h[0]and l[0]in data:
                ok=bool(num(z,k))==((l[2]!=h[2]) if s.startswith('Ne(')else(l[2]==h[2]))
                data[l[0]]['loaded'].append([n,l[1],h[1],l[2],h[2],ok])
    for r in ctx.rows:
        z=ctx.after(r)
        if not z:continue
        for _,op,key,o,width,*_ in z['access']:
            if key not in data:continue
            d=data[key];s=r['step'];n=r['n']
            if op=='write'and d['start']<n and ('::write'in s or s.startswith('(*')):d['writes'].append([n,o,width])
            if op=='read'and key in r['memory']:
                raw=r['memory'][key][-1]
                if '?'in raw or len(raw)!=32:d['complete']=False
            if op=='deallocation':
                args=re.findall(r'(?:copy|move) (_\d+)',s);ls=[octets(r,x)for x in args if local(r,x)[0]=='std::alloc::Layout']
                spec=[integer(ls[0],w),integer(ls[0][2*w:],w)]if ls else d['layout'] if 'Box<'in s else None
                d['free'].append([n,o,width,spec,'::System as 'in s])
    invoked=layout=span=compare=clean=False
    if len(block)==1:
        d=data[block[0]];reads=d['compared'];manual=d['loaded'];free=d['free']
        invoked=bool(d['writes'] and (reads or manual)and free)
        layout=bool(d['size']==16 and d['layout']==[8,16] and d['base']%8==0)
        slices=[(o,m)for n,o,m in d['slices']]
        span=bool(d['complete']and (0,8)in slices and (8,8)in slices and all(x[1:3]==[[0,8],[8,8]]for x in reads))
        if reads:compare=all(x[3]==x[4]and x[4]is not None and x[5]for x in reads)
        elif manual:
            compare=all(a==j and b==j+8 and ok and j<8 and (l==h or j==len(manual)-1)for j,(_,a,b,l,h,ok)in enumerate(manual))and (len(manual)==8 or manual[-1][3]!=manual[-1][4])
        last=max([d['start']]+[e[0]for e in reads+manual])
        clean=bool(len(free)==1 and free[0][0]>last and free[0][1:4]==[0,16,d['layout']]and free[0][4]==(d['mode']=='Machine(C)'))
        ctx.note(ctx.rows[-1],block=block[0],record=d)
    if ctx.kind=='entry':return dict(transaction=invoked)
    return dict(layout=layout,range_checked=span,comparison=compare,release=clean)



def evaluate(ctx,p):
    if not p.get('fragments'):return region(ctx,p)
    measured=sample(ctx,8)
    cases=[]
    for f in ctx.calls:
        if not f['fn'].startswith('byte_with_provenance'):continue
        end=ctx.ret(f)
        if not end:continue
        val=num(f,'_1');ix=num(f,'_3');result=integer(octets(end,'_0'),1)
        cases.append([val,ix,result])
        ctx.note(f,byte=val,index=ix,fragment=result,source_type=local(f,'_2')[0])
    expect=[0,255,129,1,128,66,126,165]
    return dict(payload=measured==expect and cases==[[v,j,v]for j,v in enumerate(expect)])

def sample(ctx,n):
    calls=ctx.frame('r27_capture')
    if len(calls)!=1 or not ctx.ret(calls[0]):return []
    f=calls[0];args=['_'+str(j+1)for j in range(n)]
    vals=[integer(octets(f,k),8,True) for k in args if local(f,k)[0]=='i64']
    ctx.note(f,words=vals)
    return vals
