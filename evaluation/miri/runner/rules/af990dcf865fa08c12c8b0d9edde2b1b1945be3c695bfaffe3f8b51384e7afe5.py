
from v2trace import *
def evaluate(ctx,p):
    seen=[];vals=[];prior=[]
    for g in ctx.find(r'::miri_run_provenance_gc\('):
        a=next((z for z in reversed(ctx.rows[:g['n']+1]) if z['fn']=='main'),None)
        if not a:continue
        owners={k:m for k,m in a['memory'].items()if m[0]=='Stack'and m[1]==4 and integer(m[-1],4)is not None}
        wrote=set()
        for r in ctx.rows[g['n']+1:]:
            m=re.search(r'^(_\d+) = .*::as_ref(?:::<[^()]+>)?\((?:move |copy )?(_\d+)\)',r['step'])
            if m:
                z=ctx.after(r);address=ptr(r,m[2]);k,off,raw=lookup(r,address)
                if k in owners and off==0 and z and ptr(z,m[1])==address and local(z,m[1])[0].endswith('Option<&u32>'):
                    seen.append(k in wrote);vals.append(integer(raw,4));prior.append(integer(owners[k][-1],4))
                    ctx.note(r,gc=g['n'],object=k,referent=integer(raw,4),after_write=k in wrote)
            if r['thread']!=g['thread']:continue
            for event in r['access']:
                k=event[2]
                if k not in owners or event[3:5]!=[0,4]:continue
                if event[1]=='write':wrote.add(k)
                if event[1]!='read':continue
                prev=ctx.rows[r['n']-1]
                z=re.search(r'^\s*(_\d+) = (?:copy |move )?(?:\(\*(_\d+)\)|.*?::(?:read|read_unaligned)(?:::<[^>]+>)?\((?:move |copy )?(_\d+)\))',prev['step'])
                if not z:continue
                loc=z[2]or z[3];value=num(r,z[1])
                ptr_ty=local(prev,loc)[0]or''
                address=ptr(prev,loc)
                if address!=owners[k][2] or local(r,z[1])[0]!='u32':continue
                raw=ptr_ty.startswith('*')or any('::as_ref('in t['step'] and any(ptr(t,j)==address and ty.startswith('*')for j,(ty,b)in t['values'].items()if ty)for t in ctx.rows[g['n']:r['n']])
                if not raw:continue
                seen.append(k in wrote);vals.append(value);prior.append(integer(owners[k][-1],4))
                ctx.note(r,gc=g['n'],object=k,read=value,after_write=k in wrote)
    if ctx.kind=='entry':return dict(gc_read=bool(seen))
    return dict(update=bool(seen)and all(seen),before=bool(prior)and all(v==4 for v in prior),after=bool(vals)and all(v==5 for v in vals))
