from v2trace import *
def evaluate(ctx,p):
    owner='main'if ctx.kind=='entry'else'__miragent_original_main'
    pin=[];gets=[];mutable=[];reads=[];w=ctx.rows[0]['_word']
    for r,z,k,s in ctx.assigned(r'.'):
        ty=local(z,k)[0]or'';a,key=addr(local(z,k)[1]);v=ptr(z,k,w)
        if r['fn']=='main'and '::black_box'in s and ty=='&usize':pin.append([a,key])
        if r['fn']!=owner:continue
        if ty in ('&usize','*const usize')and key and a:
            mem=z['memory'].get(key)
            if (mem and mem[0]=='Machine(Global)')or s.startswith('const {alloc'):
                gets.append([r['n'],a,key,ty])
        if ty.startswith(('*mut ','&mut ')):mutable.append([r['n'],v,key,ty])
        if ty=='usize':
            for e in z['access']:
                if e[1]=='read'and e[4]==w and e[2]in z['memory'] and z['memory'][e[2]][0]=='Machine(Global)':
                    reads.append([r['n'],e[5],e[2],num(z,k)])
    ctx.note(ctx.rows[-1],initial=pin,gets=gets,reads=reads,mutable=mutable)
    if ctx.kind=='entry':return dict(obtain=bool(gets or reads))
    if len(pin)!=1:return dict(identity=False,readonly=False,initial=False)
    a,key=pin[0];hit=any(e[1:3]==pin[0] for e in gets+reads)
    stable=[r['memory'][key]for r in ctx.rows if key in r['memory']]
    ro=not any(t[1]==a or t[2]==key for t in mutable)and not any(e[1:3]==['write',key]for e in ctx.access)
    value=bool(stable and all(b[:3]==['Machine(Global)',w,a]and integer(b[-1],w)==5 for b in stable)and all(t[3]==5 for t in reads if t[1:3]==pin[0]))
    return dict(identity=hit,readonly=ro,initial=value)
