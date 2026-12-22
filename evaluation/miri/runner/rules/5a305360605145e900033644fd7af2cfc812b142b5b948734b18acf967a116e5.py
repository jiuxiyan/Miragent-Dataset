
from v2trace import *
def evaluate(ctx,p):
    guards=[];projections={};parents={}
    for r in ctx.rows:
        a=ctx.after(r);s=r['step']
        if not a:continue
        key=lambda x:(r['thread'],r['depth'],r['fn'],x)
        m=re.match(r'(_\d+) = (?:copy |move )?(_\d+)$',s)
        if m:parents[key(m[1])]=parents.get(key(m[2]),key(m[2]))
        m=re.match(r'(_\d+) = (Lt|Gt|Le|Ge|Eq|Ne)\(([^,]+), ([^()]+)\)',s)
        if m:
            name,op,left,right=m.groups()
            (ta,x),(tb,y)=opval(r,left),opval(r,right)
            if ta!=tb or not ta or not re.fullmatch(r'[iu](?:size|\d+)',ta)or x is None or y is None:continue
            test={'Lt':x<y,'Gt':x>y,'Le':x<=y,'Ge':x>=y,'Ne':x!=y,'Eq':x==y}[op]
            if num(a,name)!=int(test):continue
            operand=re.search(r'(_\d+)$',left)
            if not operand and right.startswith(('copy ','move ')):
                operand=re.search(r'(_\d+)$',right);x,y=y,x;op={'Lt':'Gt','Gt':'Lt','Ge':'Le','Le':'Ge','Eq':'Eq','Ne':'Ne'}[op]
            source=parents.get(key(operand[1]),key(operand[1]))if operand else ('literal',x)
            projections[key(name)]=(source,ta,x,op,y,test,r['n'])
        m=re.search(r'(?:^assume|::assert_unchecked|::assume|^switchInt)\((?:move |copy )?(_\d+|const true)\)',s)
        if not m:continue
        cmp=projections.get(key(m[1]))
        if 'switchInt' in s and (not cmp or cmp[3]in('Eq','Ne')):continue
        if m[1]!='const true' and (local(r,m[1])[0]!='bool' or num(r,m[1])!=1):continue
        guards.append(cmp)
        ctx.note(r,guard=s,comparison=list(cmp[1:])if cmp else None)
    if ctx.kind=='entry':return dict(predicate=bool(guards))
    upper=set();lower=set()
    for d in guards:
        if not d or not d[5]:continue
        src,ty,x,op,y,test,n=d
        if op in ('Lt','Le') and x<10 and y+int(op=='Le')<=10:upper.add((src,ty,x))
        if op in ('Gt','Ge') and x>1 and y-int(op=='Ge')>=1:lower.add((src,ty,x))
    return dict(valid_bounds=bool(upper and lower),shared_input=bool(upper&lower))
