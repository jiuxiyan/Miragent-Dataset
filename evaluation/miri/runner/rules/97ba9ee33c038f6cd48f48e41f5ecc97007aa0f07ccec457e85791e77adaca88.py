
from v2trace import *
def evaluate(ctx,p):
    def fields(row,k):
        mem=row['memory'].get(k)
        if mem and mem[1]==8 and '?' not in mem[-1] and len(mem[-1])==16:
            return list(struct.unpack('<II',bytes.fromhex(mem[-1])))
    objects={};via=set();writes=[];last={}
    for r in ctx.rows:
        for loc,(t,b) in r['values'].items():
            if t=='Foo':
                k,_=alloc(r,loc)
                if k and fields(r,k):objects.setdefault(k,(r['n'],fields(r,k)))
        for k in objects:
            z=fields(r,k)
            if z:last[k]=z
        for m in re.finditer(r'\(\*(_\d+)\)|::as_ref(?:::<[^()]+>)?\((?:copy |move )?(_\d+)\)',r['step']):
            loc=m[1]or m[2];ty=local(r,loc)[0]or''
            if not ty.startswith('*'):continue
            k,off,b=lookup(r,ptr(r,loc))
            if k in objects and (off==0 and ty.endswith('Foo')or off==4 and ty.endswith(('Cell<u32>','u32'))):
                via.add(k);ctx.note(r,base=k,offset=off,ty=ty)
        for a in r['access']:
            k=a[2]
            if k in objects and r['n']>objects[k][0] and a[1]=='write'and a[3:5]==[4,4]:
                previous=ctx.rows[r['n']-1]
                if not re.search(r'::(?:set|replace|write)(?:::<[^()]+>)?\(',previous['step']):continue
                if k not in via:continue
                z=fields(r,k)
                if z:writes.append([k,z]);ctx.note(r,owner=k,result=z)
    if ctx.kind=='entry':return dict(cell_write=bool(writes))
    return dict(before=bool(writes)and all(objects[k][1]==[42,88]for k,z in writes),
        cell_result=bool(writes)and all(z[1]==10 and last[k][1]==10 for k,z in writes),
        adjacent=bool(writes)and all(last[k][0]in (42,88)for k,z in writes))
