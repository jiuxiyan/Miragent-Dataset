from v2trace import *
def evaluate(ctx,p):
    owner='main' if ctx.kind=='entry'else '__miragent_original_main'
    w=ctx.rows[0]['_word'];sources={};stored=[];pin=[];changes=[];reads={};tests=[]
    for r in ctx.rows:
        s=r['step'];z=ctx.after(r)
        if not z:continue
        n=r['n'];a=re.match(r'^(_\d+) = (.*)',s)
        if a:
            k,part=a.groups();ty=local(z,k)[0]
            if r['fn']=='main'and '::black_box' in part and ty=='&usize':
                pin.append([ptr(z,k,w),addr(local(z,k)[1])[1]])
            if r['fn']!=owner:continue
            for e in z['access']:
                if e[1]!='read' or e[4]!=w or ty!='usize':continue
                key=e[2];mem=z['memory'].get(key)
                if not mem:continue
                if mem[0]=='Machine(Global)'and e[3]==0 and mem[1]==w:
                    sources[k]=[n,mem[2],key,num(z,k)]
                if mem[0]=='Stack':reads[k]=[n,key,e[3],num(z,k)]
            m=re.match(r'^&(?:raw )?mut (_\d+)$',part)
            if m and m[1]in sources and ty in ('&mut usize','*mut usize'):
                key,off,data=lookup(z,ptr(z,k,w))
                if key and z['memory'][key][0]=='Stack' and off==0 and ['write',key,0,w]in [x[1:5]for x in z['access']]:
                    stored.append([n,key,ptr(z,k,w),integer(data,w),sources[m[1]]])
            if part.startswith('Eq(')and num(z,k)==1 and z['step'].startswith('switchInt(')and k in z['step']:
                args=re.findall(r'(?:move |copy )(_\d+)',part)
                for v in args:
                    if v in reads and len(args)==2 and all(num(r,q)==6 for q in args):tests.append([n,*reads[v]])
        if r['fn']!=owner:continue
        m=re.search(r'^\(\*(_\d+)\) = |::write(?:::<[^>]*>)?\((?:move|copy) (_\d+)',s)
        if not m:continue
        v=m[1]or m[2];base=ptr(r,v,w);obj,off,old=lookup(r,base);key,o,data=lookup(z,base)
        if obj and key==obj and off==o and o==0 and ['write',obj,0,w]in [e[1:5]for e in z['access']]:
            changes.append([n,obj,base,integer(old,w),integer(data,w),local(r,v)[0]])
    ctx.note(ctx.rows[-1],static=pin,initialized=stored,writes=changes,checks=tests)
    if ctx.kind=='entry':return dict(write=bool(changes))
    original=hit=checked=False
    for n,key,addr0,old,value,ty in changes:
        for t,target,dest,init,source in stored:
            start,base,obj,first=source
            if start<t<n and target==key and dest==addr0:
                original=bool(pin==[[base,obj]]and first==5 and not any(e[1]=='write'and e[2]==obj for e in ctx.access))
                hit=bool(obj!=target and init==first==old and ty in ('&mut usize','*mut usize')and len(changes)==1)
                checked=bool(value==6 and any(n<q<j and k==key and off==0 and v==6 for j,q,k,off,v in tests))
    return dict(origin=original,target=hit,checked=checked)
