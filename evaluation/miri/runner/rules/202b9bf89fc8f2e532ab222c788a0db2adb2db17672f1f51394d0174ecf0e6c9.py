from v2trace import *
def evaluate(ctx,p):
    word=ctx.rows[0]['_word'];width=p['width'];hits=[];known={};allowed=set();slot=None;full=None;actual=[]
    for r in ctx.rows:
        z=ctx.after(r)
        if not z or r['fn']!='main':continue
        for k,(ty,v) in r['values'].items():
            if ty=='&'+p['type'] and v.startswith('Right(') and ptr(r,k):
                known[ptr(r,k)]=addr(v)[1]
        for e in z['access']:
            op,key,o,w=e[1:5]
            if op=='write' and w<word and key in r['memory'] and key in z['memory']:
                refs=[k for k,(ty,b) in r['values'].items() if ty=='&'+p['type'] and b.startswith('Left(') and addr(b)[1]==key]
                if not refs or not re.search(r'^\(\*_\d+\)(?:\[_\d+\])? = |::write(?:_unaligned)?(?:::<.*>)?\(',r['step']):continue
                v=ptr(r,refs[0])
                if not v or v not in known:continue
                b=integer(z['memory'][key][-1][2*o:],w)
                hits.append(o==0 and w==1 and b==p['byte'])
                slot=key;full=None;allowed={v}
                ctx.note(r,slot=key,reference=v,offset=o,width=w,byte=b)
            if key==slot and o==0 and w==word:
                if op=='write' and key in z['memory']:
                    full=integer(z['memory'][key][-1],word)
                    ctx.note(r,replaced=key,address=full)
                if op=='read' and full and key in r['memory'] and full==integer(r['memory'][key][-1],word):
                    allowed.add(full)
                    ctx.note(r,loaded_slot=key,address=full)
        if not hits:continue
        m=re.fullmatch(r'(_\d+) = (.*)',r['step'])
        if not m:continue
        k,s=m.groups()
        l=re.search(r'^(?:copy|move) \(\*(_\d+)\)|::read(?:::<.*>)?\((?:move |copy )(_\d+)\)',s)
        cp=re.search(r'::copied\((?:move |copy )(_\d+)\)',s)
        if l and local(z,k)[0]==p['type']:
            a=ptr(r,l[1]or l[2]);v=num(z,k)
        elif cp and (local(r,cp[1])[0]or'').endswith('Option<&'+p['type']+'>'):
            a=ptr(r,cp[1]);b=octets(z,k)
            v=integer(b[width*2:],width,signed=True)if b and integer(b,width)==1 else None
        else:continue
        key,off,b=lookup(z,a)
        if not key or not any(e[1:5]==['read',key,off,width] for e in z['access']):continue
        through=a in allowed and (a not in known or known[a]==key)
        ok=through and v==integer(b,width,signed=True)==p['value']
        actual.append((through,ok))
        ctx.note(r,target=[key,off],address=a,through=through,loaded=v)
    if ctx.kind=='entry':return dict(partial=bool(hits and actual))
    return dict(overwritten=bool(hits)and all(hits),loaded=bool(actual)and actual[0][1] and all(ok for through,ok in actual if through))
