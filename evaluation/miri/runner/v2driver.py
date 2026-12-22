"""External assertions on a read-only Miri stream. The interpreter has no expected values or assertion channel."""
import sys, json, hashlib, gzip, os, subprocess, time, traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from toolchain import BASE
from common import load, read
from v2trace import Context
def require(x,msg):
    if not x: raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def raw(p):
    require(p.is_file() and p.resolve()==p.absolute(),'untrusted path')
    return p.read_bytes()
def data(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)
def write(p,b):
    with p.open('xb')as f:f.write(b)
def evaluate(proof,trace,out,err):
    settings=proof['expected'];rule=settings['rule']; probe=settings['probe']
    require(sha(rule.encode())==settings['rule_sha'] and
            read(BASE/'rules'/(settings['rule_sha']+'.py'))==rule.encode(),'judge checksum')
    # Only the sealed maintenance rule is executable here. The submission is input to Miri.
    ctx=Context(trace,out,err,probe['kind'],proof['plan']['slot'],proof['env']['source'],4 if proof['plan']['target'].startswith('i686')else 8)
    ns={'__name__':'registered_oracle'}
    exec(compile(rule,'registered_oracle.py','exec'),ns)
    result=ns['evaluate'](ctx,probe.get('params',{}))
    require(isinstance(result,dict) and set(result)=={v['id']for v in probe['points']},'observation list')
    return dict(answers=json.loads(data(result)),witness=ctx.witness)
def check_point(x,y):
    assert data(x)==data(y), 'observation mismatch'
def transcript(proof,verdict):
    mode=proof['mode'];obs=verdict['answers']; p=proof['expected']['probe']
    require(mode is None or mode in obs,'bad mutation id')
    stdout=['test instrumented ... '];stderr=[];code=0
    for point in p['points']:
        oid=point['id'];expect=point['expected'];value=obs[oid]
        require(data(point['wrong'])!=data(expect),'degenerate control')
        if mode==oid:value=point['wrong']
        stdout.append('__miragent_obs '+oid+' = '+data(value))
        try:check_point(value,expect)
        except AssertionError as exc:
            lineno=traceback.extract_tb(exc.__traceback__)[-1].lineno
            stderr.extend(['__miragent_reject '+oid+': independent comparison failed',
                          'assertion v2driver.py:'+str(lineno)+' check_point '+oid])
            code=101
            break
    stdout.append('FAILED' if code else 'ok')
    stdout.append('test result: %s. %d passed; %d failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s'%(
        'FAILED' if code else 'ok',int(not code),int(bool(code))))
    return code,''.join(x+'\n' for x in stdout),''.join(x+'\n' for x in stderr)
def verify_observation(folder,r,proof,runtime,identity):
    EXECUTABLE=runtime/'tc/bin/miri-observe'
    DRIVER=identity['observer']
    wd=folder/'tree';a=json.loads(raw(folder/'native.json'))
    require(a['cmd']==[str(EXECUTABLE)]+proof['args'] and a['driver']==DRIVER and a['cwd']==str(wd),'instrument command')
    require(a['instance']==r['instance'] and r['start_ns']<=a['start']<a['end']<=r['end_ns'],'instrument instance')
    stream=gzip.decompress(raw(folder/'trace.jsonl.gz'))
    out=raw(folder/'native.stdout');err=raw(folder/'native.stderr')
    require(all(sha(b)==a[k]for k,b in [('trace',stream),('out',out),('err',err)]),'instrument IO')
    require(sha(raw(folder/'native.json'))==r['native_sha256'],'instrument receipt')
    if a['code']!=0:
        require(a['code']==r['code'] and out.decode('utf-8','replace')==r['stdout'] and err.decode('utf-8','replace')==r['stderr'],'native termination')
        return None
    result=evaluate(proof,stream,out,err)
    require(json.loads(raw(folder/'derived.json'))==result,'evidence recomputation')
    require(sha(raw(folder/'derived.json'))==r['derived_sha256'],'derivation digest')
    require(transcript(proof,result)==(r['code'],r['stdout'],r['stderr']),'independent assertion mismatch')
    return result
def main():
    require(__debug__,'assertions required')
    runtime=Path(sys.argv.pop(1))
    EXECUTABLE=runtime/'tc/bin/miri-observe'
    DRIVER=load(runtime/'runtime.json')['observer']
    wd=Path.cwd();folder=wd.parent;proof=json.loads(raw(folder/'prepared.json'))
    require(proof['args']==sys.argv[1:] and wd.name=='tree','prepared command')
    require(sha(raw(EXECUTABLE))==DRIVER,'interpreter changed')
    log=wd/'out/observer.jsonl'
    env=dict(os.environ,MIRAGENT_OBSERVER_FILE=str(log))
    env.pop('MIRAGENT_MUTATE',None)
    start=time.time_ns()
    cmd=[str(EXECUTABLE)]+proof['args']
    proc=subprocess.run(cmd,env=env,capture_output=True)
    end=time.time_ns()
    out=proc.stdout;err=proc.stderr;trace=raw(log) if log.exists() else b''
    write(folder/'native.stdout',out);write(folder/'native.stderr',err)
    write(folder/'trace.jsonl.gz',gzip.compress(trace,compresslevel=2,mtime=0))
    if log.exists():log.unlink()
    code=proc.returncode
    rec=dict(cmd=cmd,driver=DRIVER,instance=proof['env']['instance'],cwd=str(wd),trace=sha(trace),
             out=sha(out),err=sha(err),start=start,end=end,code=code)
    write(folder/'native.json',(data(rec)+'\n').encode())
    if code:
        sys.stdout.buffer.write(out);sys.stderr.buffer.write(err)
        return code if code>0 else 125
    verdict=evaluate(proof,trace,out,err)
    write(folder/'derived.json',(data(verdict)+'\n').encode())
    code,out,err=transcript(proof,verdict)
    sys.stdout.write(out);sys.stderr.write(err)
    return code
if __name__=='__main__':sys.exit(main())
