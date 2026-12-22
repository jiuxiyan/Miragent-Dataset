
from v2trace import *
def evaluate(ctx,p):
    casts=[];checks=[];read_any=False
    for r,z,k,s in ctx.assigned('.*'):
        t=local(z,k)[0]or''
        if s.endswith('as &bool (Transmute)')and t=='&bool':
            m=re.match(r'(?:move |copy )?(_\d+) as ',s)
            if not m:continue
            src=ptr(r,m[1]);dst=ptr(z,k);key,off,b=lookup(z,dst)
            if src and src==dst and key and integer(b,1)in (0,1):
                casts.append([src,integer(b,1),key,off,r['n']])
                ctx.note(r,converted=src,allocation=key,byte=integer(b,1))
        if not casts:continue
        m=re.search(r'^(?:(?:copy |move |&)?\(\*(_\d+)\)|.*::(?:read|as_ref)(?:::<[^()]+>)?\((?:copy |move )?(_\d+)\))',s)
        if not m or t not in ('bool','&bool','std::option::Option<&bool>'):continue
        arg=m[1]or m[2]
        if 'bool'not in(local(r,arg)[0]or''):continue
        dest=ptr(r,arg);key,off,b=lookup(r,dest)
        if not key:continue
        if t=='bool':
            if not any(e[1]=='read' and e[2:5]==[key,off,1]for e in z['access']):continue
            value=num(z,k)
        else:
            if ptr(z,k)!=dest:continue
            value=integer(b,1)
        read_any=True
        if len(checks)==len(casts):continue
        src,v,owner,o,n=casts[-1]
        checks.append([owner==key and o==off and dest==src,value==v])
        ctx.note(r,load=dest,value=value,cast=n,allocation=key)
    if ctx.kind=='entry':return dict(bool_reference=bool(casts and read_any))
    return dict(connected=bool(checks)and len(checks)==len(casts)and all(a for a,b in checks),truth=bool(checks)and all(b for a,b in checks))
