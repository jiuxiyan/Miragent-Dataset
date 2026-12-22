from v2trace import *
def evaluate(ctx,p):
    w=ctx.rows[0]['_word'];pairs=[];blocks=[];copies=[];fetched={};addresses=[];restored={};uses=[];layouts=[]
    P='*const i32';blocktype='[(*const i32, *const i32); 1]'
    for r,z,k,s in ctx.assigned(r'.'):
        n=r['n'];dt=local(z,k)[0]or'';args=re.findall(r'(?:move |copy )(_\d+)',s)
        if dt=='usize' and args and re.search(r'::(?:addr|expose_provenance)\(|as usize \(PointerExposeProvenance\)',s):
            address,tag=addr(local(r,args[0])[1]);val=num(z,k)
            if tag and address==val:
                addresses.append([n,tag,val,'expose_provenance'in s or 'PointerExposeProvenance'in s])
    for r,z,k,s in ctx.assigned(r'.'):
        if r['fn']!='main':continue
        n=r['n'];dt=local(z,k)[0]or'';args=re.findall(r'(?:move |copy )(_\d+)',s)
        buf=octets(z,k)or'';a,tag=addr(local(z,k)[1])
        accesses=[e[1:5]for e in z['access']]
        if s.startswith('Eq(')and len(args)==2 and all(local(r,j)[0]=='usize'and num(r,j)==2*w for j in args)and num(z,k)==1:layouts.append(n)
        if dt=='(*const i32, *const i32)'and len(args)==2 and s.startswith('('):
            x,y=[addr(local(r,arg)[1])for arg in args];obj,o,raw=lookup(r,y[0])
            if x[1] and x[1]==y[1] and x[0] in (0,y[0])and y[0] and obj==y[1]and tag:
                pairs.append([n,tag,buf,obj,x[0],y[0],o,integer(raw,4,True)])
        if dt==blocktype and tag:
            if s.startswith('['):
                for t,q,b,*src in pairs:
                    if t<n and b==buf and ['read',q,0,2*w]in accesses and ['write',tag,0,2*w]in accesses:blocks.append([n,tag,b,*src])
            elif args and local(r,args[0])[0]==dt:
                # Follow any number of whole-array typed transfers, including an
                # identity transmute. Require an actual source, read and write.
                source_block=addr(local(r,args[0])[1])[1]
                for t,q,b,*src in blocks+copies:
                    if source_block!=q:continue
                    if t<n and b==buf and tag!=q and ['read',q,0,2*w]in accesses and ['write',tag,0,2*w]in accesses:
                        copies.append([n,tag,b,*src])
        if dt==P:
            for t,q,b,src,first,base,off,value in copies:
                if t<n and ['read',q,0,w]in accesses and tag==src and a==first:
                    fetched[k]=[n,src,first,base,off,value,q]
        if re.fullmatch(r'(?:move|copy) _\d+',s):
            if args[0]in fetched and dt==P:fetched[k]=fetched[args[0]]
            if args[0]in restored and dt in (P,'*mut i32'):restored[k]=restored[args[0]]
        exposed='::with_exposed_provenance'in s
        if args and ('::with_addr(' in s or '::map_addr' in s or exposed) and dt in (P,'*mut i32'):
            for variable,rec in list(fetched.items()):
                t,src,first,base,off,value,q=rec
                candidates=[x for x in addresses if t<x[0]<z['n']and x[1:3]==[src,base]and (not exposed or x[3])]
                if not candidates:continue
                if exposed:
                    if first!=base or num(r,args[0])!=base:continue
                elif variable!=args[0]or tag!=src or first!=0:continue
                if a==base:restored[k]=[n,src,base,off,value,q,exposed]
        v=re.search(r'^(?:move |copy )\(\*(_\d+)\)|::(?:read|as_ref)(?:::<[^>]*>)?\((?:move |copy )(_\d+)',s)
        if v:
            src=v[1]or v[2]
            if src not in restored:continue
            j,owner,base,off,val,q,exposed=restored[src]
            if j>=n:continue
            before=addr(local(r,src)[1])[0];hook=['read',owner,off,4]
            if dt=='i32':
                observed=num(z,k);actual=hook in accesses
            elif dt=='std::option::Option<&i32>':
                found=lookup(z,ptr(z,k,w));observed=integer(found[2],4,True)
                actual=bool(found[:2]==(owner,off) and ptr(z,k,w)==base and any(e[1:5]==hook for t in ctx.rows[z['n']:]for e in t['access']))
            else:continue
            uses.append([before==base and actual and base%4==0,val==observed==42])
            ctx.note(r,derived=restored[src],pointer=before,read=actual,value=observed)
    ctx.note(ctx.rows[-1],layout=layouts,pairs=pairs,transfers=copies,addresses=addresses,slot=list(fetched.values()),rebuilt=list(restored.values()))
    if ctx.kind=='entry':return dict(roundtrip=bool(copies and fetched and restored and uses))
    return dict(typed=bool(layouts and pairs and layouts[0]<pairs[0][0] and copies and fetched),identity=bool(uses)and all(x[0]for x in uses),value=bool(uses)and all(x[1]for x in uses))
