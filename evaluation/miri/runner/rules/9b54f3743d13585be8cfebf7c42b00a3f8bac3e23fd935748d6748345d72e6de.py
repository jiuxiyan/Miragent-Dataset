from v2trace import *
def evaluate(ctx,p):
    created=[];given=[];views=[];freed=[];w=ctx.rows[0]['_word']
    for r,z,k,s in ctx.assigned(r'.'):
        n=r['n'];ty=local(z,k)[0]or'';a=ptr(z,k,w);key,off,data=lookup(z,a)
        args=re.findall(r'(?:copy |move )(_\d+)',s)
        if '::Box::<u8>::new('in s and key and ty=='std::boxed::Box<u8>':
            mem=z['memory'][key]
            ok=mem[:3]==['Machine(Rust)',1,a]and data=='00'and any(x[1:5]==['write',key,0,1]for x in z['access'])
            created.append([n,key,a,ok])
            ctx.note(r,initial=[key,a,mem[1],data,ok])
        if '::Box::<u8>::into_raw('in s and args and key and ty=='*mut u8':
            original=lookup(r,ptr(r,args[0],w))
            if original[:2]==(key,0)and off==0:
                given.append([n,key,a,data])
                ctx.note(r,handed=[key,a])
        if ty=='&[u8]'and ('(Transmute)'in s or '::from_raw_parts' in s)and args:
            pair=octets(z,k)or'';length=integer(pair[2*w:],w)
            src=octets(r,args[0])or'';b=integer(src,w)
            if '(Transmute)'in s:
                previous=integer(src[2*w:],w) if 'usize' in (local(r,args[0])[0]or'')else None
            else:
                m=re.search(r', ((?:copy |move )?_\d+|const \d+_usize)\)',s)
                previous=opval(r,m[1])[1]if m else None
            same=bool(key and a and b==a and lookup(r,b)[:2]==(key,off)and off==0 and length in(0,1)and length==previous)
            views.append([n,key,a,length,same,data])
            ctx.note(r,slice=[key,a,length,previous,off,same])
    for row in ctx.rows:
        freed.extend([[row['n'],x[2],x[3],x[4]]for x in row['access'] if x[1]=='deallocation'])
    if ctx.kind=='entry':return dict(form=bool(created and given and views))
    results=[]
    for n,key,a,length,same,data in views:
        hand=[v for v in given if v[0]<n and v[1:3]==[key,a]]
        initial=[v for v in created if hand and v[0]<hand[-1][0] and v[1:3]==[key,a]]
        release=[v for v in freed if v[1]==key]
        ok=bool(initial and initial[-1][3]and hand[-1][-1]=='00'and data=='00')
        span=bool(same and hand and initial)
        cleanup=bool(len(release)==1 and release[0][0]>n and release[0][2:]==[0,1])
        results.append([ok,span,cleanup])
        ctx.note(ctx.rows[n],release=release)
    return {k:bool(results)and all(v[j]for v in results)for j,k in enumerate(['byte','span','cleanup'])}
