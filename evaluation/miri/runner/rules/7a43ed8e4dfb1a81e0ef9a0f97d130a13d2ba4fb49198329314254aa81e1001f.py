from v2trace import *
def evaluate(ctx,p):
    width=p['width'];writes=[]
    for r in ctx.rows:
        z=ctx.after(r)
        if not z or r['fn']!='main':continue
        m=re.search(r'^\(\*(_\d+)\) = |::write(?:_unaligned)?(?:::<.*>)?\((?:move |copy )(_\d+)',r['step'])
        if not m:continue
        v=m[1]or m[2]
        if local(r,v)[0]!='*mut u16':continue
        a=ptr(r,v);key,o,_=lookup(r,a)
        if not key or key not in z['memory'] or r['memory'][key][0]=='Machine(Global)':continue
        if not any(e[1:5]==['write',key,o,width] for e in z['access']):continue
        mem=r['memory'][key];size=mem[1];raw=mem[-1]
        types=[t for t,b in r['values'].values() if b.startswith('Left(') and addr(b)[1]==key]
        scalar=size==width and 'u16'in types
        words=size==4 and '[u16; 2]' in types
        span=width if scalar else 4 if words else p['buffer']
        valid=(scalar or words or (size in (3,4)and (size==3 or raw[6:]=='??')))
        placed=valid and o==(-mem[2])%width and a%width==0 and o+width<=span
        value=p['value'].to_bytes(width,'little').hex()
        wanted=raw[:o*2]+value+raw[2*(o+width):]
        later=[x for x in ctx.rows[z['n']:] if key in x['memory']]
        exact=bool(later) and raw[:2*span]=='00'*span and all(x['memory'][key][-1]==wanted for x in later)
        if scalar:
            readback=any(x['n']>r['n'] and local(y,k)[0]=='u16' and num(y,k)==p['value'] and
                any(e[1:5]==['read',key,0,width] for e in y['access']) for x,y,k,s in ctx.assigned(r'^(?:copy|move) \(\*_'))
            visible=readback
        else:
            elems=[int.from_bytes(bytes.fromhex(wanted[j:j+(4 if words else 2)]),'little') for j in range(0,span*2,4 if words else 2)] if exact else []
            visible=bool(elems) and ctx.stdout==(str(elems)+'\n').encode()
        writes.append((placed,exact and visible))
        ctx.note(r,buffer=key,address=a,offset=o,span=span,typed=types,before=raw,written=z['memory'][key][-1],final=later[-1]['memory'][key][-1] if later else None,visible=visible)
    if ctx.kind=='entry':return dict(stored=bool(writes))
    return dict(placed=bool(writes)and all(a for a,b in writes),content=bool(writes)and all(b for a,b in writes))
