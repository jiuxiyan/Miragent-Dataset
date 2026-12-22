
from v2trace import *
def evaluate(ctx,p):
    calls=[];done=[];correct=[];intact=[]
    for r in ctx.frame(r'(?:.*::)?write_second(?:::<.*>)?'):
        end=ctx.ret(r)
        if end is None:continue
        call=next((a for a in reversed(ctx.rows[:r['n']]) if a['thread']==r['thread']),None)
        if not call:continue
        m=re.search(r'write_second(?:::<.*>)?\(([^()]*)\)',call['step'])
        if not m:continue
        slots=m[1].split(', ');args=[]
        for j,s in enumerate(slots):
            loc='_'+str(j+1);ty=local(r,loc)[0]or''
            if not ty.startswith(('*','&')) or not ty.endswith(('u8','UnsafeCell<u8>')):continue
            key,off,b=lookup(r,ptr(r,loc))
            if key and b and '?'not in b[:2]:args.append([j,ty,key,off,integer(b,1)])
        if not args or not any(p['ty'] in t for j,t,k,o,v in args):continue
        goal=args[1]if len(args)>1 else args[0]
        _,_,key,offset,before=goal
        # The protected argument may be the only argument, or share the destination.
        # A legal lowering also moves the write past the protected dynamic extent.
        calls.append(True)
        changed=[];values={};exit_values={}
        for z in ctx.rows[r['n']+1:]:
            if z['thread']!=r['thread']:continue
            if z['n']>end['n']and z['depth']<r['depth']-1:break
            for j,t,k,o,v in args:
                mem=z['memory'].get(k)
                if not mem:continue
                data=integer(mem[-1][o*2:],1)
                if data is not None:values[k,o]=data
            for a in z['access']:
                if a[1]!='write' or a[4]!=1:continue
                if not any(a[2:4]==[k,o]for j,t,k,o,v in args):continue
                src=ctx.rows[z['n']-1]['step']
                if not re.search(r'^\(\*_\d+\) = |::write(?:::<[^>]+>)?\(',src):continue
                changed.append([a[2],a[3],values.get((a[2],a[3]))])
                ctx.note(z,call=r['n'],args=args,destination=key,write=changed[-1])
            if z['n']==end['n']:exit_values=values.copy()
            if z['n']>end['n'] and any(a[1]=='deallocation'and a[2]==key for a in z['access']):break
        done.append(bool(changed))
        correct.append(bool(changed)and all(a==key and b==offset for a,b,v in changed))
        intact.append(all((k,o)==(key,offset) or values.get((k,o))==v for j,t,k,o,v in args))
        calls[-1]=values.get((key,offset))==p['value'] and any(v==p['value']for a,b,v in changed if (a,b)==(key,offset))
        ctx.note(r,exit=end['n'],arguments=args,final=values.get((key,offset)),returned=exit_values.get((key,offset)))
    if ctx.kind=='entry':return dict(write_issued=bool(done)and all(done))
    return dict(destination=bool(done)and all(correct),value=bool(done)and all(calls),other_argument=bool(done)and all(intact))
