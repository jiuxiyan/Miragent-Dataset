
from v2trace import *
def typ(r,k):return local(r,k)[0]or''
def keys(s):return re.findall(r'_\d+',s)
def buf(r,k,w,off=0):return (octets(r,k)or'')[off*2:(off+w)*2]
def at(r,k,w):
    return integer(lookup(r,ptr(r,k))[2],w)
def val(r,k):
    t=typ(r,k);b=octets(r,k)
    if t=='bool':return integer(b,1)
    if t=='char':return integer(b,4)
    if re.fullmatch('[iu][0-9]+',t):return integer(b,int(t[1:])//8,t[0]=='i')
    return num(r,k)
def results(ctx,events):
    for r,a,b,detail in events:ctx.note(r,operand=a,result=b,detail=json.loads(json.dumps(detail)))
    if ctx.kind=='entry':return dict(operation=bool(events))
    return dict(domain=bool(events) and all(bool(x[1]) for x in events),effect=bool(events) and all(bool(x[2])for x in events))

def evaluate(ctx,p):
    kind=p['shape'];w=p['width']
    stores=[];reads=[];none=[];vs=[];adds=[];views=set()
    for r in ctx.rows:
        z=ctx.after(r);s=r['step']
        if not z:continue
        m=re.match(r'^(_\d+) = (.*)',s)
        k=m[1] if m else None;t=typ(z,k) if k else ''
        if k and (t.startswith(('*mut ','*const ','&'))):
            key=lookup(z,ptr(z,k))[0]
            if key:views.add(key)
        if re.search(r'^\(\*|^\(\(\*|::write|^_\d+ = .*transmute|Transmute',s):
            for a in z['access']:
                if a[1]=='write' and a[2]in z['memory']:stores.append([r['n'],a[2],a[3],a[4],z['memory'][a[2]][-1]])
        if k and (('discriminant(' in s and val(z,k)==0) or ('::is_none' in s and val(z,k)==1)):none.append(r['n'])
        if k and 'Add' in s and 'u8' in t:
            ops=keys(m[2])
            if ops:adds.append([r['n'],val(r,ops[0]),integer(octets(z,k),1)])
        if not k:continue
        if '::as_ref' in s and 'Option<&u8>' in t:
            key,off,b=lookup(z,ptr(z,k))
            if key and key in r['memory']:reads.append((r,key,off,integer(b,1),r['memory'][key][-1]))
        if t!=p['ty'] or not re.search(r'::read|copy \(\*|move \(\*|copy _\d+\[',s):continue
        for a in z['access']:
            if a[1]!='read' or a[4]!=w or a[2]not in r['memory']:continue
            key,off=a[2:4];mem=r['memory'][key]
            if mem[1]<p['size'] or mem[0]=='Machine(Global)':continue
            reads.append((r,key,off,integer(octets(z,k),w),mem[-1]))
    if not reads:return results(ctx,[])
    r,key,off,y,mem=reads[-1]
    wr=[v for v in stores if v[1]==key and v[0]<r['n']]
    actual=key in views and y is not None and y==integer(mem[off*2:],w)
    if kind in ('enum','wide'):
        valid=bool(wr and any(wr[0][0]<n<r['n'] for n in none)) and mem[:16]=='00'*8
        ok=off==8 and (kind=='enum' or mem=='00'*16)
    elif kind=='repr':
        coverage={n:set() for n,*_ in wr}
        for n,_,j,w0,_ in wr:coverage[n].update(range(j,j+w0))
        valid=any(b==set(range(4))for b in coverage.values()) and any(any(typ(a,k)=='*mut S' for k in keys(a['step'])) and a['n'] in coverage for a in ctx.rows)
        ok=off==0 and mem=='00000000' and y==0
    elif kind=='vec':
        valid=bool(adds) and any(n>r['n'] and x==y for n,x,_ in adds)
        ok=off==5 and any(n>r['n'] and x==y and v==y+1 for n,x,v in adds)
    else:
        valid=(kind!='write' or bool(wr)) and [o for _,i,o,_,_ in reads if i==key][:9]==list(range(9))
        ok=off==9 and mem.startswith('00'*9) and (kind!='full' or '?' not in mem) and (ctx.stdout==b'it is zero\n' if y==0 else not ctx.stdout)
    return results(ctx,[(r,actual and valid,ok,[key,off,y,mem,wr,none,adds])])
