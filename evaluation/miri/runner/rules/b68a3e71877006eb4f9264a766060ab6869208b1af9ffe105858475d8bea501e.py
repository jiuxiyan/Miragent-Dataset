from v2trace import *
def evaluate(ctx,p):
    events=[]
    for r,z,k,s in ctx.assigned(r'^(?:copy|move) \(\*_|::(?:read|as_ref)(?:\(|::)'):
        m=re.search(r'^(?:copy|move) \(\*(_\d+)\)|::(?:read|as_ref)(?:::<.*>)?\((?:copy|move) (_\d+)',s)
        if not m:continue
        v=m[1]or m[2];t=local(r,v)[0]or''
        if not t.startswith(('*const ','*mut ')):continue
        target=t.split(' ',1)[1];a=ptr(r,v);ty=local(z,k)[0]or''
        via=bool(re.search(r'::as_ref(?:\(|::)',s))
        key,offset,b=lookup(r,a)
        if target=='()':
            key,mem=alloc(r,v)
            real=bool(key and mem and mem[1]==0 and mem[2]==a and a and not any(e[1]=='read'and e[2]==key and e[4]for e in z['access']))
            result=bool(ptr(z,k)==a and 'Option<&()>'in ty)if via else ty=='()' and octets(z,k)in ('',None)
        else:
            val=integer(b,1,True)
            hooks=[e for e in z['access'] if e[1:5]==['read',key,offset,1]]
            real=bool(key and val is not None and (hooks or via))
            if via:
                loads=[]
                for rr,zz,dest,how in ctx.assigned(r'::(?:copied|cloned)(?:::|\()|^(?:copy|move) \(\*_'):
                    if rr['n']<z['n'] or not any(x[1:5]==['read',key,offset,1]for x in zz['access']):continue
                    args=re.findall(r'(?:copy |move |\*)(_\d+)',how)
                    if not args or ptr(rr,args[0])!=a:continue
                    dt=local(zz,dest)[0] or '';content=octets(zz,dest)or''
                    if dt=='std::option::Option<i8>' and content[:2]=='01':loads.append([rr['n'],integer(content[2:],1,True)])
                    if dt=='i8':loads.append([rr['n'],num(zz,dest)])
                result=bool(ptr(z,k)==a and 'Option<&i8>'in ty and loads and all(got==val for _,got in loads))
                ctx.note(z,received=loads,expected=val)
            else:result=ty==target and num(z,k)==val
        events.append([target,ty,real,result])
        ctx.note(r,pointee=target,returned=ty,allocation=key,location=a,real=real,consistent=result)
    if ctx.kind=='entry':return dict(read=bool(events))
    return dict(domain=bool(events)and all(e[0]in('()','i8')for e in events),storage=bool(events)and all(e[2]for e in events),received=bool(events)and all(e[3]for e in events))

