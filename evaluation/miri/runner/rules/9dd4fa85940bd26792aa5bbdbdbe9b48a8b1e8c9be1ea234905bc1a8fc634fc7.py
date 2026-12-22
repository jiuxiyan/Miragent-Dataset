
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
    events=[];invalid=[];converted=[];cmps=[];switches=[];assign=[]
    for r,z,k,s in ctx.assigned('.'):
        t=typ(z,k);ks=keys(s)
        if '::from_u32(' in s and 'Option<char>' in t:
            x=opval(r,s.split('(',1)[1].split(')')[0])[1]
            if x==p.get('bad') and integer(octets(z,k),4)==0x110000:invalid.append(r['n'])
        if t in ('char','bool') and ('Transmute' in s or '::from_u32_unchecked' in s or '::transmute' in s):
            left=s.split(' as ')[0] if 'Transmute'in s else s.split('(',1)[1].split(')')[0]
            ty,x=opval(r,left);y=val(z,k)
            converted.append((r,ty,x,y,k))
        if t=='bool':
            if re.search(r'^(Eq|Ne)\(|::(?:eq|ne)\(',s):
                cs=[val(r,j)if typ(r,j)=='char'else integer(lookup(z,ptr(r,j))[2],4) for j in ks if typ(r,j) in ('char','&char')]
                lit=re.findall(r"const '(.)'",s);cs.extend(ord(a) for a in lit)
                if len(cs)==2:cmps.append([r['n'],cs,val(z,k),bool(re.search(r'^Ne|::ne\(',s))])
            if s.startswith('const '):assign.append([r['n'],val(z,k)])
    for r in ctx.find('switchInt'):
        js=keys(r['step'])
        if js and typ(r,js[0])=='char':switches.append([r['n'],val(r,js[0])])
    for r,t,x,y,k in converted:
        if p['ty']=='bool':domain=x in (0,1);ok=t=='u8' and x==y
        else:
            domain=any(n<r['n']for n in invalid) and y==x and x is not None and 0<=x<=0x10ffff and not 0xd800<=x<=0xdfff
            if p['match']:ok=any(a>r['n'] and v==x and any(j>a and u==int(x!=98)for j,u in assign) for a,v in switches)
            else:ok=any(a>r['n'] and x in pair and result==int((pair[0]==pair[1])!=neg)for a,pair,result,neg in cmps)
        events.append((r,domain,ok,[t,x,y,invalid,cmps,switches,assign]))
    return results(ctx,events)
