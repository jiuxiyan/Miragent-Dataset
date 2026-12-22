"""Make semantic runs over a scalar expression at its live position in the original crate.
Only argument subtrees move to bindings. The candidate's enclosing result expression occurs once.
The unmodified, separately executed entry remains authoritative for actual reachability and types.
"""
import json
import re
import subprocess
from common import sha, read, check as need
from toolchain import SANDBOX

def spans(text, runtime, identity):
    program=runtime/'spans/target/release/review-spans'
    need(sha(read(program))==identity['spans'],'syntax helper changed')
    proc=subprocess.run(SANDBOX+[str(program)],input=text.encode(),capture_output=True,timeout=15)
    need(not proc.returncode,'expression parser unsupported')
    rows=json.loads(proc.stdout)
    for item in rows:
        lo,hi=item['root'];a,b=item['expr']
        need(0<=lo<=a<b<=hi<=len(text.encode()) and all(a<=x<y<=b for x,y in item['args']),'span boundary')
    return rows
def matched(text,config,runtime,identity):
    options=[r for r in spans(text,runtime,identity) if r['op']in config['names'] and len(r['args'])==len(config['domain'][0])]
    # A direct intrinsic and a later subtraction inside a tolerance check are different operation sites.
    if config.get('primary') and any(r['op']in config['primary'] for r in options):
        options=[r for r in options if r['op'] in config['primary']]
    out=[]
    for r in options:
        a,b=r['root']
        if any(a<y['root'][1]and b>y['root'][0]for y in out):continue
        out.append(r)
    return out
PRELUDE='''
#[inline(never)] fn __miragent_sample<T: Copy>(site:usize,k:usize,v:T){::std::hint::black_box((site,k,v));}
#[inline(never)] fn __miragent_value<T: Copy+'static,U:'static>(ordinary:T,v:U)->T{
    (&v as &dyn ::std::any::Any).downcast_ref::<T>().copied().unwrap_or(ordinary)
}
'''
def adjusted(text,config,runtime,identity):
    need('__miragent_' not in text,'reserved instrumentation namespace')
    raw=text.encode()
    records=matched(text,config,runtime,identity)
    if not records:return text
    for n,item in reversed(list(enumerate(records))):
        start,end=item['root'];pos=start
        parts=[];args=[]
        compound=item['op'].endswith('=') and item['op']!='as'
        for j,(a,b) in enumerate(item['args']):
            need(pos<=a< b <=end,'overlapping operand spans')
            arg=raw[a:b].decode();args.append(arg)
            parts.append(raw[pos:a].decode())
            if compound and j==0:
                need(re.fullmatch(r'\w+',arg),'complex compound destination')
                parts.append(arg)
            else:parts.append('(__miragent_operands.'+str(j)+')')
            pos=b
        parts.append(raw[pos:end].decode());expr=''.join(parts)
        default='('+''.join('('+a+'),' for a in args)+')'
        inputs=['__miragent_original']+['('+''.join('__miragent_value(__miragent_original.'+str(j)+',('+w+')),'for j,w in enumerate(row))+')'for row in config['domain']]
        if compound:
            lhs=args[0]
            expr='{'+lhs+'=__miragent_operands.0;'+expr+';'+lhs+'}'
        src=('{ let __miragent_original='+default+'; let mut __miragent_saved=None; '+
            'for (__miragent_k,__miragent_operands) in ['+','.join(inputs)+'].into_iter().enumerate(){'+
            'let __miragent_got=('+expr+'); __miragent_sample('+str(n)+',__miragent_k,__miragent_got);'+
            'if __miragent_k==0{__miragent_saved=Some(__miragent_got);} } '+
            ((args[0]+'=__miragent_saved.unwrap();')if compound else '__miragent_saved.unwrap()')+' }')
        raw=raw[:start]+src.encode()+raw[end:]
    return raw.decode()+PRELUDE
