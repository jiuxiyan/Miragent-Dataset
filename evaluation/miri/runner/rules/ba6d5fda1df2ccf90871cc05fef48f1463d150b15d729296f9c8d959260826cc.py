from v2trace import *
def evaluate(ctx,p):
    arrays=[];wide=[];events=[];w=ctx.rows[0]['_word']
    def pair(b):return [integer(b,w),integer((b or '')[w*2:],w)]
    for r,z,k,s in ctx.assigned(r'.'):
        n=r['n'];ty=local(z,k)[0]or'';args=re.findall(r'(?:move |copy )(_\d+)',s)
        if ty in ('&[u32; 256]','*const [u32; 256]','*mut [u32; 256]'):
            base=ptr(z,k);obj,off,data=lookup(z,base)
            if obj and z['memory'][obj][1]>=off+1024:arrays.append([n,obj,base])
        if ty=='&MuchAlign' and re.fullmatch(r'&_\d+',s):
            base,obj=addr(local(z,k)[1])
            if obj and base and obj in z['memory'] and z['memory'][obj][:3]==['Stack',0,base]:
                arrays.append([n,obj,base])
        if ty=='&dyn std::fmt::Debug' and 'Unsize,'in s and args and local(r,args[0])[0]=='&MuchAlign':
            wide.append([n,pair(octets(z,k))])
    for r in ctx.rows:
        z=ctx.after(r);n=r['n']
        if not z:continue
        m=re.search(r'::write(?:_unaligned)?(?:::<[^>]*>)?\((?:copy|move) (_\d+), (?:copy|move) (_\d+)\)|^\(\*(_\d+)\) = (?:copy|move) (_\d+)',r['step'])
        if not m:continue
        left=m[1]or m[3];right=m[2]or m[4]
        dst=ptr(r,left);base=ptr(r,right);src,tag=addr(local(r,right)[1])
        slot,off,data=lookup(r,dst);before=pair(data)
        if not slot or off or r['memory'][slot][1]!=w*2 or not any(e[1:5]==['write',slot,0,w]for e in z['access']):continue
        if not any(t=='&dyn std::fmt::Debug'and addr(v)[1]==slot for t,v in r['values'].values()):continue
        after=pair(lookup(z,dst)[2])
        prior=events[-1][0]if events else -1
        origin=bool(base and src==base and base%256==0 and any(prior<t<n and key==tag and a==base for t,key,a in arrays))
        same=bool(before[1] and before[1]==after[1] and any(prior<t<n and b==before for t,b in wide))
        reborrow=[]
        for q in ctx.rows[z['n']:]:
            zz=ctx.after(q)
            if not zz:continue
            if any(e[1]=='deallocation'and e[2]in (slot,tag)for e in zz['access']):break
            if not any(e[1:5]==['read',slot,0,w*2]for e in zz['access']):continue
            match=re.match(r'(_\d+) = ',q['step'])
            if not match:continue
            out=match[1];kind=local(zz,out)[0]or''
            if 'dyn std::fmt::Debug' in kind and pair(octets(zz,out))==after:reborrow.append([q['n'],kind])
        observed=bool(reborrow and after[0]==base and before[0]!=after[0])
        events.append([n,origin,same,observed])
        ctx.note(r,slot=slot,data=[tag,base],old=before,updated=after,reborrrow=reborrow,valid=events[-1])
    if ctx.kind=='entry':return dict(replace=bool(events and any(e[3]for e in events)))
    return dict(rounds=len(events)==20,storage=bool(events and all(e[1]for e in events)),metadata=bool(events and all(e[2]for e in events)),observed=bool(events and all(e[3]for e in events)))
