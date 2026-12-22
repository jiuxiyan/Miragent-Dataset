
from v2trace import *
def evaluate(ctx,p):
    seen=[];w=p['w'];ty=p['ty']
    for r,z,k,s in ctx.assigned('.'):
        ref='::as_ref' in s or s.startswith('&(*')
        if not (ref or re.search(r'::read(?:_unaligned)?(?:::<.*?>)?\(|^(?:copy|move) \(\*',s)):continue
        operands=[j for j in re.findall(r'_\d+',s) if (local(r,j)[0]or'').startswith(('*const ','*mut '))]
        if not operands:continue
        j=operands[0];at=ptr(r,j);to=local(r,j)[0].split(' ',1)[1]
        got=local(z,k)[0]or''
        if not (got==to if not ref else got in ('&'+to,'std::option::Option<&'+to+'>','core::option::Option<&'+to+'>') and ptr(z,k)==at):continue
        key,off,data=lookup(r,at)
        if not w:
            ok=to==ty and at is not None and at!=0 and (at%4==0 or 'read_unaligned' in s)
            seen.append((ok,ok and ('; 0]' in got)))
            ctx.note(r,source=local(r,j)[0],result=got,address=at)
            continue
        if not key or data is None or to!=ty:continue
        if not ref and not any(a[1:5]==['read',key,off,w] for a in z['access']):continue
        mem=r['memory'][key][-1];source=integer(data,w);result=source if ref else integer(octets(z,k),w)
        allowed=any(mem==b and off in pos for b,pos in p['layouts'])
        if p['ptr_array'] and len(mem)==32 and off==0:
            base=lookup(r,source)
            other=lookup(r,integer(mem[16:],8))
            allowed=base[0]!=other[0] and (base[2]or'')[:2]=='02' and (other[2]or'')[:2]=='03'
        same=key in z['memory'] and z['memory'][key][-1]==mem
        seen.append((allowed,result is not None and result==source and same))
        ctx.note(r,object=key,offset=off,snapshot=mem,source=source,result=result,kind=got)
    if ctx.kind=='entry':return dict(access=bool(seen))
    return dict(layout=bool(seen) and all(a for a,b in seen),payload=bool(seen) and all(b for a,b in seen))
