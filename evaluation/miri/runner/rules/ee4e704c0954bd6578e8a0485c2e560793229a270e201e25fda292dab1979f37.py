from v2trace import *
def data(r,idx,off,n):
    m=r['memory'].get(idx)
    if not m or not 0<=off<=m[1]-n:return None
    return integer(m[-1][2*off:],n)
def target(ctx,n,v,w):
    for m in ctx.rows[n:]:
        key,off,b=lookup(m,v)
        if key and off+w<=m['memory'][key][1]:return key,off
    return None,None
def evaluate(ctx,p):
    buf=p.get('unaligned',False)
    word=ctx.rows[0]['_word'];length=word+p.get('field',0)
    cells={};lastread={};seen=[];readbacks=[];through=[];pending={};orig={}
    for r in ctx.rows:
        z=ctx.after(r)
        if not z:continue
        n=r['n'];s=r['step'];a=re.match(r'(_\d+) = (.+)$',s)
        k=a[1] if a else None;ty=local(z,k)[0] or '';rhs=a[2]if a else ''
        ops=[e for e in z['access']if e[1] in ('read','write')]
        reads=[e for e in ops if e[1]=='read' and e[2] in r['memory']]
        writes=[e for e in ops if e[1]=='write' and e[2] in z['memory']]
        if not buf:
            arr=ty.startswith('[')and ty.endswith('; 1]')and ('i32'in ty or 'usize'in ty)
            if arr:
                obj=addr(local(z,k)[1])[1]
                if obj and any(e[2]==obj and e[3]==0 and e[4]==length for e in writes):
                    b=data(z,obj,0,length)
                    roots=[e[2] for e in reads if e[2]in cells and e[3:5]==[0,length] and cells[e[2]][0]==b]
                    if roots:
                        cells[obj]=(b,cells[roots[0]][1]+[[n,obj,'transfer']])
                    elif 'usize' in ty and b is not None and b in pending:
                        src,when=pending[b];cells[obj]=(b,cells[src][1]+[[when,src,'source'],[n,obj,'address']])
                    elif '&i32' in ty and b is not None:
                        cells[obj]=(b,[[n,obj,'array']])
            if not arr:
                for e in reads:
                    obj,off,size=e[2:5]
                    if obj not in cells or size!=word or off not in (0,word):continue
                    b,chain=cells[obj];v=data(r,obj,off,word)
                    if v is None or v!=(b>>(off*8))% (1<<(8*word)):continue
                    if len(chain)==1:
                        if ptr(z,k)==v:pending[v]=(obj,n)
                        continue
                    if not (ty in p['pointers'] or ty in ('usize','bool') or 'Option<&i32>'in ty):continue
                    if ty in p['pointers']+['usize'] and ptr(z,k)!=v:continue
                    readbacks.append((n,obj,off,v,chain,True))
        else:
            # Copy of a contiguous byte window, including the entire stored pointer.
            if re.search(r'::copy(?:_nonoverlapping|_from_slice)?(?:::|[(])',s):
                for u in reads:
                    if u[4]!=2*word:continue
                    src=(u[2],u[3]+word//2)
                    if src not in orig:continue
                    t,v,path=orig[src]
                    for b in writes:
                        if b[4]!=u[4] or b[2]==src[0] or data(r,u[2],u[3],u[4])!=data(z,b[2],b[3],b[4]):continue
                        dst=(b[2],b[3]+word//2)
                        if data(z,*dst,word)==v:orig[dst]=(n,v,path+[[n,*dst,'bytes']])
            if re.search(r'::write|^\(\*',s):
                for e in writes:
                    obj,off,size=e[2:5]
                    if size!=word or z['memory'][obj][1]<2*word:continue
                    v=data(z,obj,off,word)
                    if not v or not any(ptr(r,j)==v and local(r,j)[0] in p['pointers']for j in re.findall(r'_\d+',s)):continue
                    path=[[n,obj,off,'store']]
                    if v in lastread and lastread[v][1]!=obj and lastread[v][2]==off:path=lastread[v][4]+[[n,obj,off,'word']]
                    orig[obj,off]=(n,v,path)
            if '::read_unaligned' in s and ty in p['pointers']:
                v=ptr(z,k)
                for e in reads:
                    obj,off,size=e[2:5]
                    if size!=word or (obj,off)not in orig:continue
                    t,stored,path=orig[obj,off]
                    if stored!=v or data(r,obj,off,word)!=v:continue
                    ok=off==word//2 and (len(path)>1 or p['local_transfer'])
                    entry=(n,obj,off,v,path,ok)
                    lastread[v]=entry;readbacks.append(entry)
        for e in reads:
            if e[4]!=p['width']:continue
            y=data(r,e[2],e[3],p['width'])
            if ty=='i32' and num(z,k)!=y:continue
            if ty not in ('i32','bool','std::option::Option<i32>'):continue
            through.append((n,e[5],e[2],e[3],y))
    # When both fields are actually loaded the second is the required observation.
    proof=[]
    for n,obj,off,v,chain,ok in readbacks:
        key,start=target(ctx,n,v,p['width'])
        hit=[e for e in through if e[0]>=n and e[1:4]==(v,key,start)]
        stored=next((data(m,key,start,p['width'])for m in ctx.rows[n:]if key and key in m['memory']),None)
        selected=off==p.get('field',off)
        ctx.note(ctx.rows[n],chain=chain,slot=[obj,off],restored=v,source=[key,start],stored=stored,reads=[list(h)for h in hit])
        proof.append((ok,selected,stored==p['value'],bool(hit) and all(e[-1]==p['value']for e in hit)))
    if ctx.kind=='entry':return {'recovered':bool(proof)}
    out={'copied':any(t[0]for t in proof),'origin':any(t[0] and t[1] and t[2]for t in proof),'value_ok':any(all(t)for t in proof)}
    if 'field' in p:out['selected']=any(t[0]and t[1]for t in proof)
    return out
