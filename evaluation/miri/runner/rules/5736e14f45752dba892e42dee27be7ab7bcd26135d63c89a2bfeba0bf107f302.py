from v2trace import *
def evaluate(ctx,p):
    width=p['bytes'];owned=[];addresses={};transfer=[];deallocs=[];release=[];writes=[]
    for r in ctx.rows:
        s=r['step'];z=ctx.after(r)
        if z is None:continue
        made=re.search(r'::(?:alloc|allocate|alloc_zeroed|new|leak|into_raw)(?:::<.+>)?\(',s)
        m=re.match(r'^(_\d+) = ',s)
        if made:
            for key,mem in z['memory'].items():
                if key in r['memory'] or mem[0]in('Stack','Machine(Global)'):continue
                if mem[1]not in(1,2,4,8):continue
                if mem[2]is None:continue
                addresses[key]=(mem[1],mem[2],mem[3],r['n'])
                ctx.note(r,allocated=key,memory=mem,call=s)
        if '::into_raw('in s and m:
            a=ptr(z,m[1]);key,off,_=lookup(z,a)
            if key and key in addresses and off==0:owned.append(key)
        trans=re.search(r'::(from_raw_parts|from_raw|dealloc|deallocate)(?:::<.+>)?\(',s)
        if trans:
            for v in re.findall(r'(?:move |copy )(_\d+)',s):
                t=local(r,v)[0]or''
                if not (t.startswith('*')or 'NonNull<'in t):continue
                pos=ptr(r,v);key,off,b=lookup(r,pos)
                if not key:continue
                d=r['memory'][key];restore=trans[1]in ('from_raw','from_raw_parts')
                linked=not restore or (m and (ptr(z,m[1])==pos or 'Vec<'in (local(z,m[1])[0]or'')and octets(z,m[1])and integer(octets(z,m[1])[16:],8)==pos))
                transfer.append([r['n'],key,off,d[-1],bool(linked),trans[1]])
                ctx.note(r,transfer=trans[1],object=key,offset=off,layout=d[:3],data=b,restored=bool(linked))
        for a in z['access']:
            if a[1]=='deallocation'and a[2]in addresses:
                deallocs.append((r['n'],a[2],a[3],a[4]));ctx.note(r,released=a[2:5])
            if a[1]=='write'and a[2]in addresses and a[2]in z['memory']and re.search(r'::write(?:::<.*>)?\(|^\(\*_\d+\) = ',s):
                writes.append((r['n'],a[2],a[3],a[4],z['memory'][a[2]][-1]));ctx.note(r,written=a[2:5],value=writes[-1][-1])
    route=bool(transfer)and (not p['box'] or any(q[-1]=='from_raw'for q in transfer))and (not p['zero']or bool(writes))
    if ctx.kind=='entry':return dict(reclaimed=route)
    pairing=[];sizes=[];effects=[]
    for t,key,offset,b,linked,method in transfer:
        obj=addresses.get(key)
        if not obj:
            pairing.append(False);continue
        n,base,start,first=obj
        release=[e for e in deallocs if e[1]==key]
        pairing.append(bool(linked)and offset==0 and first<t and len(release)==1 and release[0][0]>=t and list(release[0][2:])==[0,n]and(not p['box']or key in owned))
        sizes.append(n==width and base%width==0)
        if p['zero']:effects.append(any(first<j<t and tag==key and o==0 and count==width and data=='0e000000'for j,tag,o,count,data in writes)and b=='0e000000')
        elif p['box']:effects.append(start==b=='0000')
        else:effects.append(bool(release)and release[0][0]>=t)
    return dict(same_allocation=bool(pairing)and all(pairing),layout=bool(sizes)and all(sizes),state=bool(effects)and all(effects))
