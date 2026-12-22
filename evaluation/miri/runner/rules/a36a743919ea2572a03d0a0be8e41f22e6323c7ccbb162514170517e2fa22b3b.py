from v2trace import *
def evaluate(ctx,p):
    width=p['width'];initial={};loads=[];refs={}
    for r in ctx.rows:
        z=ctx.after(r)
        if not z or r['fn']!='main':continue
        for e in z['access']:
            op,key,o,w=e[1:5];mem=z['memory'].get(key)
            if op=='write' and mem and mem[1]==width and mem[0]!='Machine(Global)':
                seen=initial.setdefault(key,{})
                for j in range(o,o+w):seen.setdefault(j,mem[-1][j*2:j*2+2])
        m=re.match(r'(_\d+) = (.*)',r['step'])
        if not m:continue
        k,s=m.groups();ty=local(z,k)[0]or''
        operands=re.findall(r'(?:move |copy |\(\*)(_\d+)',s)
        if not operands:continue
        v=operands[0];source=local(r,v)[0]or''
        ad=ptr(r,v)
        if '::as_ref' in s and source in ('*const u64','*mut u64')and ptr(z,k)==ad and ad:
            refs[ad]=r['n'];continue
        paths=[]
        if ty==p['type'] and (re.search(r'::(?:atomic_load|AtomicU64::load|read_unaligned|read)(?:::<.+>)?\(',s) or re.match(r'^(?:copy|move) \(\*_',s)) and (source in ('*const u64','*mut u64') or source.endswith('::AtomicU64')):
            paths.append((ad,num(z,k),'read_unaligned' in s,'atomic_load' in s or 'AtomicU64::load'in s))
        if '::eq('in s and ty=='bool' and source=='&&u64':
            for u in operands:
                a=integer(lookup(r,ptr(r,u))[2],width)
                if a in refs and num(z,k)==1:paths.append((a,integer(lookup(r,a)[2],width),False,False))
        for a,val,unaligned,atomic in paths:
            key,o,b=lookup(r,a)
            if not key or key not in initial or key not in z['memory']:continue
            mem=r['memory'][key]
            if not any(e[1:5]==['read',key,o,width] for e in z['access']):continue
            ok=0<=o and o+width<=mem[1] and (unaligned or a%width==0)
            before=integer(b,width)
            fresh=all(initial[key].get(j)=='00' for j in range(width)) and val==before==0
            loads.append((ok,fresh))
            ctx.note(r,storage=[key,o],address=a,loaded=val,before=before,width=width,atomic=atomic,unaligned=unaligned,initialized=fresh)
    if ctx.kind=='entry':return dict(loaded=bool(loads))
    return dict(aligned=bool(loads)and all(a for a,b in loads),fresh=bool(loads)and all(b for a,b in loads))
