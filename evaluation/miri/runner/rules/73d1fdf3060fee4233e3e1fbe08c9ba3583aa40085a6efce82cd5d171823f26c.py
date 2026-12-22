from v2trace import *
def typ(r,k):return local(r,k)[0]or''
def coords(r,k):return lookup(r,ptr(r,k))[:2]
def transfer(ctx,p,n,a):
    if p['path']=='scalar':return True
    word=ctx.rows[0]['_word'];copies={};writes={};hi=None
    for r in ctx.rows[:n+1]:
        if r['fn']!='main':continue
        for _,op,key,o,w,*_ in r['access']:
            mem=r['memory'].get(key)
            if not mem:continue
            b=mem[-1]
            if p['path']=='array' and mem[1]==3*word and o<=word and o+w>=2*word and integer(b[2*word:],word)==a:
                if op=='write' and w%word==o%word==0:copies[key]=r['n']
                elif op=='read' and o==word==w and key in copies and r['n']>copies[key]:
                    ctx.note(r,write=copies[key],array=key,offset=o,slot=a)
                    return True
            if p['path']=='byte' and mem[1]==word and integer(b,word)==a and o==word-1 and w==1 and b[-2:]=='00':
                if op=='read':hi=r['n']
                if op=='write' and hi is not None and hi<r['n']:
                    if key in writes and writes[key]<r['n']:
                        ctx.note(r,high_check=hi,first=writes[key],second=r['n'],storage=key,address=a)
                        return True
                    writes[key]=r['n']
    return False

def evaluate(ctx,p):
    w=p['width'];ty=p['type'];exposed={};restored=[];loads=[];links={};options={};pairs={};read_any=False
    def observe(r,z,info,v,kind):
        nonlocal read_any
        a,cell=info;key,o=cell;mem=r['memory'].get(key)
        hit=any(x[1:5]==['read',key,o,w] for x in z['access'])
        before=integer(mem[-1][2*o:],w,signed=True) if mem and mem[2] is not None and mem[2]+o==a else None
        read_any|=hit
        loads.append(hit and v==before==p['value'])
        ctx.note(r,through=list(cell),mode=kind,loaded=v,stored=before,read_event=hit)
    for r,z,k,s in ctx.assigned('.*'):
        if r['fn']!='main':continue
        t=typ(z,k)
        e=re.search(r'::(?:addr|expose_provenance)(?:::<.*>)?\((?:move |copy )(_\d+)\)',s)
        a=re.search(r'(?:move|copy) (_\d+) as usize',s)
        src=e[1] if e else a[1] if a and 'PointerExposeProvenance'in s else None
        if t=='usize' and src and typ(r,src).startswith('*')and num(z,k)==ptr(r,src)and coords(r,src)[0]:
            exposed[num(z,k)]=coords(r,src);ctx.note(r,exposed=list(coords(r,src)),address=num(z,k))
        q=re.search(r'::(with_addr|map_addr|with_exposed_provenance|with_exposed_provenance_mut)(?:::<.*>)?\((?:move |copy )(_\d+)',s)
        m=re.match(r'(?:move|copy) (_\d+)(?: as .* \((?:PtrToPtr|Transmute)\))?$',s)
        info=links.get(m[1]) if m else None
        byref=re.fullmatch(r'&\(\*(_\d+)\)',s)
        pair=re.fullmatch(r'\((?:move|copy) (_\d+), (?:move|copy) (_\d+)\)',s)
        field=re.fullmatch(r'(?:copy|move) \((_\d+)\.([01]): &i32\)',s)
        if byref:info=links.get(byref[1])
        if pair:pairs[k]=[links.get(v)for v in pair.groups()]
        if field and field[1]in pairs:info=pairs[field[1]][int(field[2])]
        links.pop(k,None)
        if info and t.startswith(('*','&')) and ptr(z,k)==info[0]:links[k]=info
        if t in ('*const '+ty,'*mut '+ty) and q and ptr(z,k) in exposed:
            op=q[1];ad=ptr(z,k);origin=exposed[ad]
            valid=coords(z,k)==origin and origin[0] in r['memory']
            if op in ('with_addr','map_addr'):valid=valid and coords(r,q[2])==origin
            if valid:
                via=transfer(ctx,p,r['n'],ad);restored.append(via)
                links[k]=(ad,origin);ctx.note(r,restored=list(origin),address=ad,operation=op,transfer=via)
        l=re.search(r'^(?:copy|move) \(\*(_\d+)\)|::(?:read|read_unaligned)(?:::<.*>)?\((?:move |copy )(_\d+)\)',s)
        if l and t==ty:
            v=l[1]or l[2];cell=coords(r,v)
            if cell[0] and any(x[1:5]==['read',*cell,w] for x in z['access']):read_any=True
            if v in links and ptr(r,v)==links[v][0]:observe(r,z,links[v],num(z,k),'load')
        l=re.search(r'::as_ref(?:::<.*>)?\((?:move |copy )(_\d+)\)',s)
        if l and l[1]in links and t.endswith('Option<&'+ty+'>') and ptr(r,l[1])==ptr(z,k)==links[l[1]][0]:
            options[k]=links[l[1]];ctx.note(r,option=k,pointer=ptr(z,k))
        if '::copied(' in s and t.endswith('Option<'+ty+'>'):
            for v in re.findall(r'(?:move|copy) (_\d+)',s):
                if v in options and ptr(r,v)==options[v][0]:
                    b=octets(z,k)
                    val=integer(b[2*w:],w,signed=True) if b and integer(b,w)==1 else None
                    observe(r,z,options[v],val,'copied')
        if 'Option<&'+ty+'>'in s and '::eq('in s and t=='bool':
            args=[ptr(r,v)for v in re.findall(r'(?:move|copy) (_\d+)',s)]
            for v,link in options.items():
                if not local(r,v)[1].startswith('Left(') or addr(local(r,v)[1])[0]not in args or ptr(r,v)!=link[0]:continue
                mem=lookup(r,link[0])[2]
                observe(r,z,link,integer(mem,w,signed=True) if mem and num(z,k)==1 else None,'option_eq')
    if ctx.kind=='entry':return dict(roundtrip=bool(restored and read_any))
    return dict(restored=bool(restored)and all(restored),loaded=bool(loads)and all(loads))
