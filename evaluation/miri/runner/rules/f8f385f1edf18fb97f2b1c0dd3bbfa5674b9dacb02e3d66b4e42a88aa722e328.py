from v2trace import *
def evaluate(ctx,p):
    scalar=p['scalar'];width=4 if scalar else 1
    kind='i32'if scalar else'u8';original=p['input'];offset=p['index'];value=p['value']
    writes=[];derivations=[];reads=[];checks=[]
    for r in ctx.rows:
        z=ctx.after(r)
        if not z:continue
        s=r['step'];n=r['n'];m=re.match(r'(_\d+) = (.*)',s)
        if m and local(z,m[1])[0]=='*mut '+kind and ('&raw mut 'in s or '::from_mut' in s or '::addr_of_mut' in s):
            a=ptr(z,m[1]);key,o,_=lookup(z,a)
            if key:derivations.append([n,key,o])
        if m and ' = Eq('in s and num(z,m[1])==1:
            args=re.findall(r'(?:copy|move) (_\d+)',s)
            if re.search('switchInt|assert',z['step']):checks.append([n,args])
        assigns=re.match(r'(?:\(\*_\d+\)|_\d+)(?:\[[^\]]+\])? = ',s)
        via=re.search(r'::write(?:::<.*>)?\((?:copy|move) (_\d+)',s)
        for e in z['access']:
            _,op,key,o,w=e[:5]
            if w!=width or key not in r['memory']:continue
            mem=r['memory'][key]
            if mem[0]not in('Machine(Rust)','Stack','Machine(C)'):continue
            if op=='read'and m and local(z,m[1])[0]==kind:
                reads.append([n,key,o,m[1],num(z,m[1])]);continue
            if op!='write' or key not in z['memory'] or not(via or assigns and ('(*'in s.split(' = ')[0]or'['in s.split(' = ')[0])):continue
            if via and lookup(r,ptr(r,via[1]))[:2]!=(key,o):continue
            writes.append([n,key,o,mem[-1],z['memory'][key][-1]])
    proper=preserved=effect=False
    candidates=[x for x in writes if (scalar and any(a[1:]==x[1:3]and a[0]<x[0]for a in derivations))or(not scalar and original in x[3])]
    if len(candidates)==1:
        n,key,o,b,a=candidates[0]
        history=[x['memory'][key][-1]for x in ctx.rows[n+1:]if key in x['memory']]
        old=integer(b[2*o:],width,True)
        if scalar:
            proper=(o%width==0 and old is not None)
            preserved=a[:2*o]==b[:2*o]and a[2*(o+width):]==b[2*(o+width):]
            loaded=[x for x in reads if x[1:3]==[key,o]and n<x[0] and x[4]==value]
            effect=any(any(j>x[0]and x[3]in args for j,args in checks)for x in loaded)
        else:
            head=b.index(original)//2
            literal=[k for r in ctx.rows[:n+1] for k,m in r['memory'].items() if m[0]=='Machine(Global)'and original in m[-1]]
            proper=o==head+offset and bool(literal)and key not in literal
            preserved=all(s[:2*o]==b[:2*o] and s[2*(o+width):]==b[2*(o+width):]for s in history)
            effect=True
        effect=bool(effect and history and all(integer(s[2*o:],width)==value for s in history))
        ctx.note(ctx.rows[n],location=[key,o],before=b,after=a,observed=history[-1]if history else None,reads=reads[:8],checks=checks[:6],origins=derivations)
    if ctx.kind=='entry':return dict(write=bool(writes))
    return dict(destination=proper,adjacent=preserved,result=effect)

