"""Read-only query functions on typed pre-step state. Missing bytes never default to zero."""
import json,re,struct,math
def check(x,msg):
    if not x: raise ValueError(msg)
def addr(s):
    m=re.search(r'0x([0-9A-Fa-f_]+)\[([a-zA-Z0-9_]+)\]',s)
    return (int(m[1].replace('_',''),16),m[2]) if m else (None,None)
def local(r,k):
    return r['values'].get(k,(None,''))
def alloc(r,k):
    a,i=addr(local(r,k)[1])
    return i,r['memory'].get(i)
def octets(r,k):
    ty,s=local(r,k)
    if s.startswith('Left('):
        a,i=addr(s)
        mem=r['memory'].get(i)
        if not mem or mem[2] is None or a<mem[2]:return None
        return mem[-1][2*(a-mem[2]):]
    if s.startswith('Right(Scalar'):
        vals=re.findall(r'0x([\da-fA-F_]+)(\[)?',s)
        if not vals:return None
        out=''
        for v,tag in vals:
            val=v.replace('_','')
            size=(r.get('_word',8)*2 if tag else (len(val)+1)//2*2)
            out+=bytes.fromhex(val.zfill(size))[::-1].hex()
        return out
    return None
def integer(b,n=None,signed=False):
    if b is None:return None
    if n is not None:
        b=b[:n*2]
        if len(b)<n*2:return None
    if '?' in b or not b:return None
    return int.from_bytes(bytes.fromhex(b),'little',signed=signed)
def num(r,k,typ=None):
    t=typ or local(r,k)[0];b=octets(r,k)
    if not t or not b or '?' in b:return None
    if t in ('f16','f32','f64') and len(b)*4==int(t[1:]):
        return struct.unpack('<'+{'f16':'e','f32':'f','f64':'d'}[t],bytes.fromhex(b))[0]
    return integer(b,signed=t.startswith('i'))
def lookup(r,ptr):
    if ptr is not None:
        for i,m in r['memory'].items():
            if m[2] is not None and m[2]<=ptr<m[2]+m[1]:
                return i,ptr-m[2],m[-1][(ptr-m[2])*2:]
    return None,None,None
def ptr(r,k,word=8):
    return integer(octets(r,k),word)
def opval(r,expr):
    expr=expr.strip()
    v=re.fullmatch(r'(?:copy |move )?(_[0-9]+)',expr)
    if v:return local(r,v[1])[0],num(r,v[1])
    v=re.fullmatch(r'const (-?[0-9]+)_(u(?:8|16|32|64|128|size)|i(?:8|16|32|64|128|size))',expr)
    if v:return v[2],int(v[1])
    v=re.fullmatch(r'const ([-+0-9.eE]+|[+-]?(?:NaN|inf))_?(f16|f32|f64)',expr)
    if v:
        fmt='<'+{'f16':'e','f32':'f','f64':'d'}[v[2]]
        return v[2],struct.unpack(fmt,struct.pack(fmt,float(v[1])))[0]
    v=re.fullmatch(r'const (?:core::|std::)?(f32|f64)(?:::<impl \1>)?::(INFINITY|NEG_INFINITY|NAN)',expr)
    if v:return v[1],float(dict(INFINITY='inf',NEG_INFINITY='-inf',NAN='nan')[v[2]])
    return None,None
class Context:
    def __init__(self,trace,out,err,kind,slot,source,word=8):
        lines=trace.splitlines()
        check(len(lines)>1,'missing observer trace')
        end=json.loads(lines.pop())
        check(end.get('end')==len(lines) and end.get('truncated') is False,'truncated observation')
        self.rows=list(map(json.loads,lines));self.stdout=out;self.stderr=err;self.kind=kind;self.slot=slot;self.source=source
        self.witness=[];self.access=[];self.follow={}
        last={};self.calls=[]
        for n,r in enumerate(self.rows):
            r['_word']=word
            check(r['n']==n and all(r['access']),'observer gap')
            self.access.extend(r['access'])
            if r['pc']=='bb0[0]':self.calls.append(r)
            key=(r['thread'],r['depth'],r['fn'])
            if key in last:self.follow[last[key]]=r
            if r['step']=='return':last.pop(key,None)
            else:last[key]=n
        check(all(end['access']),'truncated memory hooks')
        self.access.extend(end['access'])
        check(any(r['fn']=='main' and r['thread']==0 for r in self.calls),'missing executable entry')
        check(any(r['fn']=='main' and r['thread']==0 and r['step']=='return' for r in self.rows),'incomplete main')
    def after(self,r):return self.follow.get(r['n'])
    def ret(self,r):
        p=r
        while p and p['step']!='return':p=self.after(p)
        return p
    def note(self,r,**values):
        self.witness.append([r['n'],r['fn'],r['pc'],values])
    def find(self,pattern):
        return [r for r in self.rows if re.search(pattern,r['step'])]
    def frame(self,pattern):
        return [r for r in self.calls if re.fullmatch(pattern,r['fn'])]
    def performed(self,pattern):
        for r in self.find(pattern):
            if self.after(r) is not None:
                self.note(r,step=r['step']);return True
        return False
    def assigned(self,pattern):
        for r in self.rows:
            match=re.match(r'^(_\d+) = (.*)$',r['step'])
            if match and re.search(pattern,match[2]) and self.after(r) is not None:
                yield r,self.after(r),match[1],match[2]
