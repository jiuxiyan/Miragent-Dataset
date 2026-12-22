from v2trace import *
def evaluate(ctx,p):
    reads=[];mod=[]
    for r,z,k,s in ctx.assigned(r'AtomicI64::'):
        if re.search(r'::(?:store|swap|fetch_\w+|compare_exchange\w*)\(',s):
            mod.append(r['n'])
        m=re.search(r'AtomicI64::load\((?:copy|move) (_\d+), (?:copy|move) (_\d+)\)',s)
        if not m:continue
        arg,how=m.groups();address,key=addr(local(r,arg)[1])
        recv=ptr(r,arg,r['_word']);block,o,x=lookup(z,recv)
        if not block or not (local(r,arg)[0]or'').endswith('::AtomicI64'):continue
        before=r['memory'].get(block);after=z['memory'][block];order=num(r,how)
        access=[e[1]for e in z['access']if e[0]==r['thread']and e[2:6]==[block,o,8,recv]]
        if 'read' not in access:continue
        loc=bool(recv==address and key==block and recv and recv%8==0 and r['_word']==4 and after[1]>=o+8 and access==['read'])
        current=integer(x,8,True);val=integer(octets(z,k),8,True)
        prior=integer(before[-1][2*o:],8,True) if before else None
        same=bool(current==val==0 and local(z,k)[0]=='i64'and (prior==0 if before else after[0]=='Machine(Global)'))
        reads.append([order==0,loc,same])
        ctx.note(r,allocation=[block,o,recv,after[0]],order=order,access=access,values=[prior,current,val])
    if ctx.kind=='entry':return dict(load=bool(reads))
    return dict(order=len(reads)==1 and reads[0][0] and not mod,backing=bool(reads)and all(a[1]for a in reads),returned=bool(reads)and all(a[2]for a in reads))
