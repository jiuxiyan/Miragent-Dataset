from v2trace import *
def evaluate(ctx,p):
    w=ctx.rows[0]['_word'];owner='main' if ctx.kind=='entry'else '__miragent_original_main'
    pin=[];objects=[];slots=[];loads=[];result=[];derived={}
    for r,z,k,s in ctx.assigned(r'.'):
        n=r['n'];ty=local(z,k)[0]or'';a,tag=addr(local(z,k)[1]);b=octets(z,k)or''
        if r['fn']=='main' and '::black_box' in s and ty=='&i32':pin.append([ptr(z,k,w),tag])
        if r['fn']!=owner:continue
        if ty=='Data'and s.startswith('Data {'):
            arg=re.search(r'ptr: (?:move|copy) (_\d+)',s)
            if not arg:continue
            base,source=addr(local(r,arg[1])[1])
            if source and integer(b[2:],w)==base and len(b)==(1+w)*2 and ['write',tag,1,w]in [e[1:5]for e in z['access']]:
                objects.append([n,tag,b,base,source])
        if ty=='Wrapper'and s.startswith('Wrapper {'):
            for j,obj,raw,base,source in objects:
                if not any(e[1:5]==['read',obj,0,w+1]for e in z['access']):continue
                for e in z['access']:
                    if e[1:3]!=['write',tag]or e[4]!=w+1:continue
                    off=e[3]
                    if b[off*2:(off+1+w)*2]==raw:slots.append([n,tag,off,base,source])
        for t,obj,off,base,source in list(slots):
            if t>=n:continue
            events=[e[1:5]for e in z['access']]
            if ty=='Data' and ['read',obj,off,1+w]in events and integer(b[2:],w)==base and tag:
                slots.append([n,tag,0,base,source])
            if ['read',obj,off+1,w] in events and ty in ('&i32','*const i32') and a==base and tag==source:
                loads.append([n,base,source,k,off+1,obj])
                derived[k]=n
        operands=re.findall(r'(?:move |copy |\*)(_\d+)',s)
        if ty in ('&i32','*const i32','std::option::Option<&i32>') and operands and operands[0]in derived and ptr(z,k,w)==ptr(r,operands[0],w):
            derived[k]=derived[operands[0]]
        for t,base,source,v,offset,obj in loads:
            if not any(derived.get(x)==t for x in operands):continue
            if t>=n:continue
            if ['read',source,0,4]not in [a[1:5]for a in z['access']]:continue
            if ty=='i32':value=num(z,k)
            elif ty=='std::option::Option<i32>' and integer(b,4)==1:value=integer(b[8:],4,True)
            else:continue
            storage=z['memory'].get(source)or r['memory'].get(source)
            if not storage or storage[2]!=base:continue
            result.append([t,n,source,base,value,integer(storage[-1],4,True),storage[0]])
    ctx.note(ctx.rows[-1],globals=pin,aggregates=objects,fields=slots,full_words=loads,values=result)
    if ctx.kind=='entry':return dict(both=bool(result))
    return dict(field=bool(result and slots and loads),target=bool(result and len(pin)==1 and all([x[3],x[2]]==pin[0]and x[-1]=='Machine(Global)'for x in result)),value=bool(result and all(x[4]==x[5]==0 for x in result)))
