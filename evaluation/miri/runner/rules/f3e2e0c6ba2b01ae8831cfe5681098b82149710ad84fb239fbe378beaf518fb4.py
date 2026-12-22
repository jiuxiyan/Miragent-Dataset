from v2trace import *
def ty(r,k):return local(r,k)[0]or''
def isvec(t,base='i32',n=2):
    return t in (base+'x'+str(n),'std::simd::Simd<'+base+', '+str(n)+'>','core::simd::Simd<'+base+', '+str(n)+'>')
def arr(r,k,base='i32',n=2):
    b=octets(r,k)
    code={'i32':'i','u32':'I','u64':'Q','i64':'q','i8':'b','u8':'B','i16':'h','u16':'H','f32':'f','usize':'Q'}[base]
    size=struct.calcsize('<'+code)*2*n
    if b and len(b)>=size and '?'not in b[:size]:
        return list(struct.unpack('<'+code*n,bytes.fromhex(b[:size])))
def keys(s):return re.findall(r'(?:move |copy )(_\d+)',s)
def signed(n):return ((n+(1<<31))&0xffffffff)-(1<<31)
import collections
def decode(r,k,n,w=4):
    b=octets(r,k)
    if not b or len(b)<n*w*2 or '?'in b[:n*w*2]:return None
    return [integer(b[2*j*w:],w)for j in range(n)]
def last(ctx,r,key):
    return next((v['memory'][key][-1]for v in reversed(ctx.rows[r['n']:])if key in v['memory']),None)
def direct(ctx,p):
    width=p['width'];write=p['write'];index=p['indexed']
    valid=[];effects=[];coverage=[];binding={}
    for r,z,k,s in ctx.assigned('.*'):
        inputs=keys(s)
        if not write and inputs and inputs[0]in binding:
            old=binding[inputs[0]]
            if s.startswith(('move ','copy '))and decode(z,k,4,width)==old:binding[k]=old
            if re.search(r'::(?:bitxor|add|sub|simd_add|simd_sub|simd_xor)(?:::<.*>)?\(',s)and decode(r,inputs[0],4,width)==old:
                new=decode(z,k,4,width);effects.append(new==old);ctx.note(r,after=new,expected=old)
        m=re.search(r'::(simd_masked_(?:load|store)|(?:load|store)_select(?:_unchecked|_ptr)?|(?:gather|scatter)(?:_or(?:_default)?|_select(?:_unchecked|_ptr)?|_ptr)?|simd_(?:gather|scatter))(?:::<.*>)?\(',s)
        if not m or not s.startswith(('std::','core::')) or not inputs:continue
        op=m[1]
        if ('store' in op or 'scatter'in op)!=write:continue
        if index and ('gather'not in op and 'scatter'not in op):continue
        if not write and not isvec(ty(z,k),p['type'],4):continue
        dst=None;values=None;enable=None;indices=None;pointers=None
        for j,key in enumerate(inputs):
            t=ty(r,key)
            if t.startswith(('*','&')):dst=key
            elif 'Simd<*'in t:pointers=decode(r,key,4,8)
            elif 'Mask<' in t:
                size=8 if 'isize'in t else 4
                v=decode(r,key,4,size)
                if v and all(x in(0,2**(size*8)-1)for x in v):enable=[bool(x)for x in v]
            elif isvec(t,'usize',4):indices=decode(r,key,4,8)
            elif 'simd_masked_'in op and j==0 or op in('simd_scatter','simd_gather')and j==len(inputs)-1:
                size=8 if 'isize'in t or 'i64'in t else 4 if 'i32'in t else 1
                v=decode(r,key,4,size)
                if v and all(x in(0,2**(size*8)-1)for x in v):enable=[bool(x)for x in v]
            elif isvec(t,p['type'],4):values=decode(r,key,4,width)
        if enable is None:
            if 'select'in op or op.startswith('simd_'):continue
            enable=[True]*4
        if values is None and not write and 'or_default'in op:values=[0]*4
        if values is None and not write and 'gather_ptr'in op:values=[0]*4
        if not values:continue
        if pointers is None:
            if dst is None:continue
            base=ptr(r,dst)
            if base is None:continue
            if index and not indices:continue
            indices=indices or list(range(4))
            pointers=[base+width*x for x in indices]
            if '['in ty(r,dst)and octets(r,dst)and len(octets(r,dst))==32:
                length=integer(octets(r,dst)[16:],8)
                if 'unchecked'not in op:enable=[e and i<length for e,i in zip(enable,indices)]
        align=16 if 'SimdAlign::Vector'in s else (width if 'SimdAlign::Element' in s else 1)
        legal=(not align or pointers[0]%align==0)and any(enable)
        expected={};observations=[];expected_out=[];slots=[];allowed={}
        for q,(flag,pos,val)in enumerate(zip(enable,pointers,values)):
            if not flag:
                if not write:expected_out.append(val)
                continue
            name,off,b=lookup(r,pos)
            if not name or len(b)<width*2:
                legal=False;continue
            slots.append([name,off,width])
            if write:
                expected.setdefault(name,bytearray.fromhex(r['memory'][name][-1]) if '?'not in r['memory'][name][-1]else None)
                if expected[name]is None:legal=False;continue
                expected[name][off:off+width]=val.to_bytes(width,'little')
                allowed.setdefault((name,off),set()).add(val)
            else:
                expected_out.append(integer(b,width))
        valid.append(legal)
        kind='write'if write else'read';actual=[]
        targets={a[0]for a in slots}
        for e in z['access']:
            if e[1]==kind and e[2]in targets:
                if e[4]==width:actual.append(e[2:5])
                elif e[4]==width*4:actual.extend([[e[2],e[3]+j*width,width]for j in range(4)])
        coverage.append(bool(slots)and sorted(actual)==sorted(slots))
        if write:
            success=bool(expected)
            for name,want in expected.items():
                if want is None:success=False;continue
                finish=last(ctx,z,name);result=z['memory'].get(name,[None])[-1]
                observations.append([name,r['memory'][name][-1],want.hex(),result,finish])
                success=success and finish==result==want.hex()
            effects.append(success)
        else:
            out=decode(z,k,4,width);binding[k]=out
            effects.append(bool(out)and expected_out==out and all(r['memory'][name][-1]==z['memory'].get(name,[None])[-1]for name in targets))
            observations.append([expected_out,out])
        ctx.note(r,method=op,mask=enable,indices=indices,addresses=pointers,operands=values,observations=observations,requested=slots,actual=actual)
    if not valid:return None
    return True,all(valid),all(coverage),all(effects)
def block(z,key,off,width):
    m=z['memory'].get(key)
    if not m or off+width>m[1]:return None
    val=m[-1][2*off:2*(off+width)]
    return val if len(val)==2*width and '?'not in val else None
def ordered(ctx,e,step):
    return len(e)==4 and len({v[0]for v in e})==1 and [v[1]for v in e]==[e[0][1]+step*j for j in range(4)]
def manual(ctx,p):
    w=p['width'];write=p['write'];index=p['indexed'];name=p['type']
    records=[];reads=[];stores=[];arrived=[];vectors=[];idx=[];snap={};lastread=None
    for r in ctx.rows:
        z=ctx.after(r);s=r['step']
        if not z:continue
        m=re.match(r'(_\d+) = (.+)',s);t=ty(z,m[1])if m else ''
        if m and isvec(t,'usize',4):idx.append(decode(z,m[1],4,8))
        if m and isvec(t,name,4)and '::from_array('in s:
            v=octets(z,m[1])
            if v:
                vectors.append(v)
                inp=keys(s)[0]if keys(s) else None
                if not index and not write and inp and ty(r,inp)=='[i32; 4]':
                    b=octets(r,inp)
                    if b and len(b)==32:arrived.append((r,b,v))
        if m and re.search(r'::(?:copy_from_slice|copy_to_slice|copy|copy_nonoverlapping|from_slice|read_unaligned|write_unaligned)(?:::<.*>)?\(',s)and not index:
            src=[e for e in z['access']if e[1]=='read'and e[4]==16 and block(r,e[2],e[3],16)]
            dst=[e for e in z['access']if e[1]=='write'and e[4]==16 and block(z,e[2],e[3],16)]
            if ('::from_slice('in s or '::read_unaligned' in s) and isvec(t,'i32',4) and src and not write:
                a=src[0];first=block(r,a[2],a[3],16);actual=octets(z,m[1])
                ctx.note(r,loads=a[2:5],initial=first,actual=actual)
                matches=first==actual
                for v,y,loc,expr in ctx.assigned(r'::select\('):
                    parts=keys(expr)
                    if v['n']<=r['n']or len(parts)!=3 or octets(v,parts[1])!=actual:continue
                    mb=arr(v,parts[0],'i32',4);one=arr(v,parts[1],'i32',4);other=arr(v,parts[2],'i32',4)
                    if not mb or not one or not other:continue
                    selected=[x if b else u for b,x,u in zip(mb,one,other)]
                    matches=matches and set(mb)<={-1,0}and selected==arr(y,loc,'i32',4)
                    ctx.note(v,mask=mb,operand=one,other=other,value=arr(y,loc,'i32',4))
                records.append((True,True,True,matches))
            for a in src:
                for b in dst:
                    if a[2]==b[2]:continue
                    source=block(r,a[2],a[3],16);actual=block(z,b[2],b[3],16)
                    old=r['memory'].get(b[2]);after=z['memory'].get(b[2])
                    if not old or not after:continue
                    target=old[-1][:b[3]*2]+source+old[-1][b[3]*2+32:]
                    correct=source==actual and target==after[-1]and last(ctx,z,b[2])==target
                    records.append((True,True,True,correct))
                    ctx.note(r,bulk_read=a[2:5],bulk_write=b[2:5],input=source,actual=actual)
        isstore=re.match(r'(?:\(\*_\d+\)|(?:\(\*_\d+\)|_\d+)\[_\d+\]) = ',s)or re.search(r'::write(?:_unaligned)?(?:::<.+>)?\(',s)
        isread=re.search(r' = (?:copy |move )?(?:\(\*_\d+\)|_\d+\[_\d+\])|::(?:read|read_unaligned|copied)(?:::<.*>)?\(',s)
        if not isstore and not isread:continue
        for e in z['access']:
            if e[4]!=w:continue
            key,off=e[2],e[3]
            if e[1]=='read'and isread:
                val=block(r,key,off,w)
                if val is None:continue
                lastread=[key,off,val,r['n']];reads.append(lastread)
            if e[1]=='write'and isstore:
                val=block(z,key,off,w)
                if val is None or key not in r['memory']:continue
                snap.setdefault(key,r['memory'][key][-1])
                stores.append([key,off,val,lastread,r['n']]);lastread=None
    if records:
        return tuple(all(it[j]for it in records)for j in range(4))
    if index and not write:
        for key in dict.fromkeys(a[0]for a in reads):
            series=[a for a in reads if a[0]==key]
            if len(series)!=4 or not vectors:continue
            positions=[a[1]for a in series];expected=''.join(a[2]for a in series)
            actual=vectors[-1]
            ctx.note(ctx.rows[series[0][-1]],location=key,indices=positions,values=expected,vector=actual)
            return True,positions in idx,len(set(positions))>1,expected==actual
    for key,old in snap.items():
        series=[a for a in stores if a[0]==key]
        if len(series)!=4 or not all(z[3]for z in series):continue
        e=[z[3]for z in series];pos=[z[1]for z in series]
        active=ordered(ctx,e,w)
        if not index:active=active and ordered(ctx,series,w)
        else:active=active and pos in idx
        result=last(ctx,ctx.rows[series[-1][-1]],key)
        want=old
        for dest,n,val,src,num in series:want=want[:2*n]+src[2]+want[2*(n+w):]
        correct=all(x[2]==x[3][2]for x in series)and result==want and (not index or ''.join(y[2]for y in e)in vectors)
        ctx.note(ctx.rows[series[0][-1]],paired=series,initial=old,wanted=want,obtained=result)
        return True,bool(result)and len({j[0]for j in e})==1 and e[0][0]!=key,active,correct
    if not write and not index and arrived:
        rec,source,got=arrived[-1]
        eligible=not reads or any(ordered(ctx,reads[j:j+4],w) and ''.join(q[2]for q in reads[j:j+4])==source for j in range(len(reads)))
        ctx.note(rec,array=source,vector=got)
        return True,True,eligible,got==source
    return False,False,False,False

def evaluate(ctx,p):
    observed=direct(ctx,p)or manual(ctx,p)
    if ctx.kind=='entry':return dict(memory_operation=observed[0])
    return dict(regions=observed[1],active_lanes=observed[2],effects=observed[3])
