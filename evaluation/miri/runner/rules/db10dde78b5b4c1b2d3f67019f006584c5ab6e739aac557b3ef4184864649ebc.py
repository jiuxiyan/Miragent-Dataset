from v2trace import *
def evaluate(ctx,p):
    w=ctx.rows[0]['_word'];sources={};downs=[];access=[];drops=[];comparisons=[];derefs=[];readbacks=[]
    for r,z,k,s in ctx.assigned(r'.'):
        n=r['n'];a=ptr(z,k,w);key,o,b=lookup(z,a)
        args=re.findall(r'(?:move|copy) (_\d+)',s)
        if '::rc::Rc::<'in s and '::new('in s and args and key and o==0:
            box=ptr(r,args[0],w);bk,bo,bits=lookup(r,box)
            if bk and bo==0 and 'Box<i32>'in local(r,args[0])[0] and integer((b or '')[4*w:],w)==box:
                sources[key]=[n,a,bk,integer(bits,4,True),integer(b,w)]
        if '::downgrade('in s and key in sources and args:
            if integer(lookup(r,ptr(r,args[0],w))[2],w)==a:downs.append([n,key])
        if '::as_ptr(' in s and '::Weak::<'in s and args:
            root=integer(lookup(r,ptr(r,args[0],w))[2],w)
            old=lookup(r,root)[0]
            count=integer(z['memory'][key][-1],w) if key else None
            access.append([n,key,o,a,old,count])
        if '::deref(' in s and '::rc::Rc<'in s:derefs.append([n,key,o,a])
        if '::ptr::eq::<'in s and len(args)==2 and num(z,k)==1:
            left,right=[ptr(r,j,w)for j in args]
            if left==right:comparisons.append([n,left])
        if '::drop::<'in s and '::rc::Rc<'in s and args:
            control=ptr(r,args[0],w);old,_,before=lookup(r,control);after=lookup(z,control)[2]
            if old in sources:drops.append([n,old,integer(before,w),integer(after,w)])
        if local(z,k)[0]=='i32' and num(z,k)is not None:
            for _,op,bk,off,width,*_ in z['access']:
                if op=='read'and width==4 and off==0:readbacks.append([n,bk,num(z,k)])
    def linked(a):
        n,key,o,addr0,owner,count=a
        if key not in sources or key!=owner or o!=w*2:return False
        start,base,bk,_,_0=sources[key]
        return bool(addr0==base+2*w and any(start<dn<n and dk==key for dn,dk in downs))
    def live_load(a,stop):
        n,key,o,addr0,owner,count=a
        if not linked(a) or not count:return False
        start,base,box,val,initial=sources[key]
        reads=[q['n']for q in ctx.rows[n+1:stop] for e in q['access'] if e[1:5]==['read',key,o,w]]
        return bool(reads and val==42 and initial==1 and any(reads[0]<=j<stop and bk==box and v==42 for j,bk,v in readbacks))
    ok=before=after=False
    if drops and sources and access:
        stop,first,c,d=drops[0]
        early=[e for e in access if e[0]<stop and e[1]==first]
        late=[e for e in access if e[0]>stop]
        ok=bool(early and late and all(linked(a)for a in access)and c and c-1==d and all(sum(e[1:3]==['deallocation',q]for e in ctx.access)==1 for k,v in sources.items()for q in (k,v[2])))
        if early:
            equality=any(a[0]<n<stop and raw==a[3] and any(t<n and key==first and u==raw for t,key,_,u in derefs)for a in early for n,raw in comparisons)
            before=bool(equality and any(live_load(a,stop)for a in early))
        if late:
            after=True
            for a in late:
                n,key,o,addr0,owner,count=a
                if not linked(a):after=False;break
                if count:
                    payload_used=any(e[1:5]==['read',key,o,w]for q in ctx.rows[n+1:] for e in q['access'])
                    if sources[key][3]!=42 or (payload_used and not live_load(a,len(ctx.rows))):after=False
                else:
                    if key!=first or d!=0 or any(e[1:5]==['read',key,o,w]for q in ctx.rows[n+1:]for e in q['access']):after=False
    ctx.note(ctx.rows[-1],inner=[[k,v]for k,v in sources.items()],weakened=downs,raw=access,released=drops,equal=comparisons,loads=readbacks)
    if ctx.kind=='entry':return dict(raw=bool(access))
    return dict(linked=ok,initial=before,after=after)

