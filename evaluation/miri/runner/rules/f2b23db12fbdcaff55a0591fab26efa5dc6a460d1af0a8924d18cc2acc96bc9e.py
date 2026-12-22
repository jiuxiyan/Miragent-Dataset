from v2trace import *
def evaluate(ctx,p):
    meta=[];strings=[];generators=[];pointers=[];calls=[];w=ctx.rows[0]['_word']
    def words(b,n=2):return [integer((b or'')[2*w*j:],w)for j in range(n)]
    for r,z,k,s in ctx.assigned(r'.'):
        n=r['n'];t=local(z,k)[0]or'';args=re.findall(r'(?:move |copy )(_\d+)',s)
        if t=='Meta'and s.startswith('Meta::new()'):
            meta.append([n,addr(local(z,k)[1])[0],words(octets(z,k),3)])
        if t=='std::string::String' and '::to_string('in s and args:
            a=addr(local(z,k)[1])[0];cap,h,ln=words(octets(z,k),3)
            src,size=words(octets(r,args[0]));key,off,data=lookup(z,h)
            literal=lookup(z,src)[2]
            ok=bool(key and cap>=ln==size==5 and literal and data[:10]==literal[:10]==b'hello'.hex())
            strings.append([n,a,h,ok])
        if 'Unsize,'in s and t.endswith('dyn Empty') and args and local(r,args[0])[0]in ('&()','&mut ()','*const ()','*mut ()'):
            a,v=words(octets(z,k))
            if a and v and ptr(r,args[0])==a:
                generators.append([n,v,r['fn']])
        if t in ('*mut FunnyPointer','*const FunnyPointer')and ('(Transmute)'in s or '::from_raw_parts' in s):
            pointers.append([n,words(octets(z,k))])
    for r,z,k,s in ctx.assigned(r'FunnyPointer::from_data_ptr\('):
        n=r['n'];t=local(z,k)[0]or'';args=re.findall(r'(?:move |copy )(_\d+)',s)
        if r['fn']=='main'and 'FunnyPointer::from_data_ptr('in s and len(args)==2:
            f=ctx.rows[n+1]
            if f['fn']!='FunnyPointer::from_data_ptr' or t!='&FunnyPointer':continue
            end=ctx.ret(f)
            if not end or end['n']>=z['n']:continue
            data,info=[ptr(r,v)for v in args];owner=lookup(f,data)[2];cap,a,ln=words(owner,3)
            printed=lookup(f,a)[2]
            real=bool(any(m<n and d==data and h==a and ok for m,d,h,ok in strings) and ptr(f,'_1')==data and printed and ln==5 and printed[:10]==b'hello'.hex())
            obj=words(octets(z,k));ret=words(octets(end,'_0'))
            inside=[x for x in pointers if n<x[0]<z['n'] and x[1]==obj]
            proof=[x for x in generators if inside and x[0]<inside[-1][0] and x[1]==obj[1]]
            # The original, prevalidated unsafe entry alternative passes the already derived table.
            metadata=[x for x in meta if x[0]<n and x[2][0] and x[2][1:]==[0,1]and
                      (info==x[1] and words(lookup(f,info)[2],3)==x[2]or info==obj[1] and any(j<n for j,_,_ in proof))]
            legal=bool(metadata and proof and ptr(f,'_2')==info)
            returned=bool(proof and inside and data==obj[0] and obj==ret and local(end,'_0')[0]==t and all(v[1]!=obj[1]for v in meta))
            calls.append([real,legal,returned])
            ctx.note(r,string=strings,argument=[data,info],meta=meta,coercions=proof,constructed=inside,ret=ret,received=obj)
    if ctx.kind=='entry':return dict(invoke=bool(calls))
    return {k:bool(calls)and all(x[j]for x in calls)for j,k in enumerate(['data','layout','vtable'])}
