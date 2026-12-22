from v2trace import *
def select(records,x,y,mask):
    """Replay either of two equivalent integer selects in operation order."""
    want=y if mask else x;ax=x & ~mask;ay=y & mask
    def relevant(op,a,b,c,after=-1):
        return [n for n,name,u,v,res in records if n>after and name==op and res==c and ((a,b)==(u,v) or (a,b)==(v,u))]
    for n in relevant('xor',x,y,x^y):
        for m in relevant('and',x^y,mask,(x^y)&mask,n):
            last=relevant('xor',x,(x^y)&mask,want,m)
            if last:return [n,m,last[0]]
    for a in relevant('and',x,~mask,ax):
        for b in relevant('and',y,mask,ay):
            last=relevant('or',ax,ay,want,max(a,b))
            if a!=b and last:return [a,b,last[0]]
    return []
def evaluate(ctx,p):
    pair=[b'false !',b'true !'];groups=[];prints=[];flags={};w=ctx.rows[0]['_word'];g=None
    for r,z,k,s in ctx.assigned(r'.'):
        if r['fn']!='main':continue
        n=r['n'];dt=local(z,k)[0]or'';args=re.findall(r'(?:copy |move )(_\d+)',s)
        args0=args[0]if args else '';value=num(z,k)
        if ' as i128 (IntToInt)'in s and local(r,args0)[0]=='bool':flags[k]=num(r,args0)
        if s.startswith('Neg(')and dt=='i128'and args0 in flags:
            g=dict(n=n,flag=flags[args0],mask=value,ints=[],bytes=[],offset=[],material=[],utf=[],display=[],printed=[])
            groups.append(g)
        if '::_print('in s:prints.append(n)
        if g is None:continue
        op=re.search(r'^(?:Bit(And|Or|Xor))\(|::bit(and|or|xor)\(',s)
        if op and len(args)==2 and dt in ('i128','u8','usize'):
            name=(op[1]or op[2]).lower();u,v=[num(r,a)for a in args]
            if any(local(r,a)[0]!=dt for a in args)or None in (u,v,value):continue
            if {'and':u&v,'xor':u^v,'or':u|v}[name]!=value:continue
            g[dict(i128='ints',u8='bytes',usize='offset')[dt]].append([n,name,u,v,value])
        if '::to_le_bytes('in s and dt=='[u8; 8]':g['material'].append([n,octets(z,k),addr(local(z,k)[1])[1]])
        if '::from_utf8('in s and args:
            used=octets(r,args0)or'';key,off,raw=lookup(r,ptr(r,args0,w));ln=integer(used[w*2:],w)
            if key and ln is not None:g['utf'].append([n,key,off,ln,raw[:2*ln]])
        if '::wrapping_add('in s and len(args)==2 and dt.startswith('*const '):
            key,off,data=lookup(r,ptr(r,args0,w));index=num(r,args[1])
            if key and off==0 and index in (0,2*w)and ptr(z,k,w)==ptr(r,args0,w)+index:
                g['material'].append([n,index,key])
        if '::new_display::<&str>'in s and args:
            holder,offset,b=lookup(r,ptr(r,args0,w));key,off,d=lookup(r,integer(b,w));ln=integer((b or '')[2*w:],w)
            if holder and ln is not None:g['display'].append([n,holder,key,off,ln,(d or'')[:2*ln],integer(b,w)])
        if '::_print('in s and g['display']:
            j,holder,key,off,length,raw,a=g['display'][-1]
            key,off,d=lookup(z,a)
            used=[e[2]for e in z['access']if e[1]=='read']
            if key and key in used and holder in used:g['printed'].append([n,key,off,length,d[:2*length]])
    if ctx.kind=='entry':return dict(bitwise=bool(len(prints)==2 and len(groups)==2 and all(x['ints']or x['offset']or x['bytes']for x in groups)))
    order=[(x['flag'],x['mask'])for x in groups]==[(1,-1),(0,0)]
    good=[];output=[];lines=[]
    for x in groups:
        flag=x['flag'];mask=x['mask']
        if flag not in (0,1)or mask!=-flag:continue
        want=pair[flag];lines.append(want)
        length=select(x['ints'],7,6,mask)
        packed=select(x['ints'],int.from_bytes(pair[0],'little'),int.from_bytes(pair[1],'little'),mask)
        offset=select(x['offset'],0,2*w,mask&((1<<(8*w))-1))
        by=[];cursor=-1
        for left,right in zip(pair[0],pair[1].ljust(7,b'\0')):
            record=select([op for op in x['bytes']if op[0]>cursor],left,right,mask&255)
            if not record:break
            cursor=record[-1];by.append(record)
        ok=False
        if len(x['printed'])==1:
            n,key,off,ln,raw=x['printed'][0]
            if offset:
                ok=any(offset[-1]<q<n and idx==flag*2*w and any(e[1:5]==['read',obj,idx,2*w] for r in ctx.rows[q:n]for e in r['access'])for q,idx,obj in x['material'])
            if length:
                for j,obj,a,m,txt in x['utf']:
                    if not (j<n and length[-1]<j and [key,off,ln,raw]==[obj,a,m,txt]):continue
                    if packed and any(packed[-1]<k<j and block==obj and bits==want.hex().ljust(16,'0')for k,bits,block in x['material']):ok=True
                    if len(by)==7 and cursor<j and all(any(e[1:5]==['write',obj,t,1]for r in ctx.rows[op[-1]:j]for e in r['access'])for t,op in enumerate(by)):ok=True
            output.append(ln==len(want) and raw==want.hex())
        good.append(ok)
        ctx.note(ctx.rows[x['n']],flag=flag,mask=mask,selection=[packed,by,length,offset],material=x['material'],parsed=x['utf'],display=x['display'],printed=x['printed'])
    return dict(order=order,integer_selection=len(good)==2 and all(good),output=len(output)==2 and all(output) and ctx.stdout==b''.join(a+b'\n'for a in lines))
