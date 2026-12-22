
from v2trace import *
def evaluate(ctx,p):
    ops=[];roots={};typed=[]
    for r,z,k,s in ctx.assigned('.'):
        ty=local(z,k)[0] or ''
        a,key=addr(local(z,k)[1])
        if key and key in z['memory'] and ty in ('*mut u32','*mut u8','[u8; 20]','[u32; 5]','[u32; 2]') and z['memory'][key][1] in (8,20):
            roots.setdefault(key,ty)
    for r in ctx.rows:
        z=ctx.after(r)
        if not z or not re.search(r'^\(\*_\d+\) = |::(?:write|write_unaligned|copy_nonoverlapping)(?:::<.*?>)?\(|copy_nonoverlapping\(',r['step']):continue
        for a in z['access']:
            _,how,key,start,size=a[:5]
            if how!='write' or size!=4 or key not in r['memory'] or key not in z['memory']:continue
            old=r['memory'][key][-1];new=z['memory'][key][-1]
            v=integer(new[2*start:],4)
            copy='copy_nonoverlapping' in r['step']
            if not copy and any(local(r,x)[0]=='*mut u32' and addr(local(r,x)[1])[1]==key for x in re.findall(r'_\d+',r['step'])):typed.append((key,v))
            if key in roots:
                ops.append((key,start,v,old,new,copy,any(b[1]=='read' and (b[2],v) in typed and b[4]==4 for b in z['access'])))
                ctx.note(r,loc=[key,start],value=v,from_scratch=copy,prior=old,result=new)
    if ctx.kind=='entry':return dict(stores=bool(typed and len(ops)>=2))
    good=len(ops)==2 and ops[0][0]==ops[1][0]
    if not good:return dict(region=False,values=False)
    key=ops[0][0];width=1 if 'u8' in roots[key] else 4
    end=next(z['memory'][key][-1]for z in reversed(ctx.rows)if key in z['memory'])
    expected=bytearray(len(end)//2)
    snapshots=[]
    for start in (0,width):
        expected[start:start+4]=(42).to_bytes(4,'little')
        snapshots.append(expected.hex())
    return dict(region=[o[1] for o in ops]==[0,width] and all(not o[5] or o[6] for o in ops),
        values=[o[2] for o in ops]==[42,42] and ops[0][3]=='00'*(len(end)//2) and [o[4] for o in ops]==snapshots and end==snapshots[-1])
