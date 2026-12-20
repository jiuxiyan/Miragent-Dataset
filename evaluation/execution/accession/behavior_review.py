"""Compare outcomes within each supplied observer and retain previous revisions. No program execution."""
from register import *
from catalog import archives
import tarfile
from itertools import product
DISPUTES=OUT/'P5.45'
SUP=OUT/'P5.46'
NEW={'A-089','A-116'}

def docs():
    from visibility import PARSER,nodes,COMMENTS
    result=[]
    for side,p,h in archives(TASKS['A-116']):
        require(sha(original_bytes(p))==h,'wrong release')
        with tarfile.open(p,'r:gz') as z:
            b=z.extractfile(p.stem+'/src/lib.rs').read()
        doc={}
        for fn in nodes(PARSER.parse(b).root_node):
            if fn.type!='function_item':continue
            name=fn.child_by_field_name('name').text.decode()
            if name not in {'size','used','free','init_from_slice'}:continue
            if not any(v.type=='visibility_modifier'for v in fn.named_children):continue
            lines=[]
            x=fn.prev_named_sibling
            while x and x.type in COMMENTS|{'attribute_item'}:
                if x.type=='line_comment'and x.text.startswith(b'///'):lines.insert(0,x.text.decode().strip('/\r\n '))
                x=x.prev_named_sibling
            require(name not in doc,'ambiguous public contract')
            doc[name]=' '.join(lines)
        require(len(doc)==4 and all(doc.values()),'documentation incomplete')
        result.append(dict(side=side,docs_set=fingerprint(doc),
              distinguishes_capacity='not necessarily the total amount of bytes' in doc['size'],
              alignment_clause='truncated to the nearest alignment' in doc['init_from_slice']))
    return result

def inspect():
    from disputes import collect,render as earlier
    from differences import diagnostics
    from benign import inspect as observations
    from observations import inspect as checks
    require(earlier(collect(True))['observations.csv']==(DISPUTES/'observations.csv').read_bytes()and
         table(diagnostics())==(SUP/'accounting.csv').read_bytes()and
         table(observations()[0])==(SUP/'observations.csv').read_bytes(),'prior controls changed')
    index={}
    for seq,name in [('earlier','prior'),('primary','observations')]:
        for f in sorted((MAC/'batches').glob('*/'+name+'.csv')):
            for v in load(f):
                if v['a_id'] not in cohort(55):continue
                k=(v['a_id'],seq,v['run'],v['role'],v['side'])
                require(k not in index,'repeated record')
                index[k]=v
    data=[]
    for r in load(DISPUTES/'observations.csv'):
        i,s,u,role,side=(r[k]for k in ('a_id','sequence','run','role','side'))
        if s=='supplement':
            item=load(PRIVATE/'secondary'/u/i/side/'receipt.json')['results'][role]
            c,h=item['client'],item['stdout']
        else:
            item=index.pop((i,s,u,role,side))
            require(r['evidence']==item['evidence_sha256'],'wrong observation')
            c,h=item['client_sha256'],item['stdout_sha256']
        data.append((i,s,u,role,side,r['classification'],c,h if r['classification']=='pass'else '',r['evidence']))
    for (i,s,u,role,side),item in index.items():
        require(i in NEW and s=='primary'and item['miri']=='pass','unexpected leftover')
        source,=[v for v in checks(i,u,side,fingerprint(load(MAC/'environment.json')))if v['role']==role]
        require(item=={k:str(v)for k,v in source.items()},'changed historical observation')
        data.append((i,s,u,role,side,'pass',item['client_sha256'],item['stdout_sha256'],item['evidence_sha256']))
    for r in load(SUP/'observations.csv'):
        if r['a_id']not in NEW:continue
        require(r['series']=='results' and r['outcome']in ('assertion','pass'),'new series')
        data.append((r['a_id'],'expanded',r['round'],r['role'],r['side'],
                   'pass' if r['outcome']=='pass'else 'assertion_difference',r['client_sha256'],r['output_sha256'],r['receipt']))
    return [dict(zip(('a_id','sequence','turn','role','side','outcome','client','stdout','proof'),row))
            for row in sorted(data)],docs()

def render(events,statements):
    require(len(events)==140 and len({tuple(r[x]for x in ('a_id','sequence','turn','role','side')) for r in events})==140
            and {r['a_id']for r in events}==set(cohort(55)),'event coverage drift')
    for v in events:
        require(v['role']in {'public','private'} and v['side'] in {'old','reference'} and
             (v['outcome']=='pass')==bool(v['stdout']) and all(re.fullmatch('[a-f0-9]{64}',v[k])for k in ('proof','client')),
             'unverifiable event')
    require({v['side']for v in statements}=={'old','reference'} and len(statements)==2 and
            all((str(v[k])=='True')==(v['side']=='reference')for v in statements for k in
              ('distinguishes_capacity','alignment_clause')),'contract scope changed')
    prior=keyed(DISPUTES/'review.csv')
    bridge=keyed(out(52)/'historical-integrity.csv')
    pairs=[];cases=[]
    for i in cohort(55):
        raw=[r for r in events if r['a_id']==i]
        runs=sorted({(r['sequence'],r['turn']) for r in raw})
        for seq,u in runs:
            for role in ('public','private'):
                a,b=[next(r for r in raw if (r['sequence'],r['turn'],r['role'],r['side'])==(seq,u,role,side))
                     for side in ('old','reference')]
                ok=lambda d:d['outcome']=='pass'
                if 'compile_blocked' in (a['outcome'],b['outcome']):label='compile_blocked'
                elif all(map(ok,(a,b))):label='passed_identical' if a['stdout']==b['stdout']else 'passed_different_output'
                elif ok(a)!=ok(b):label='one_pass'
                else:label='neither_passed'
                pairs.append(dict(a_id=i,sequence=seq,turn=u,role=role,old=a['outcome'],reference=b['outcome'],
                     same_client=a['client']==b['client'],result=label,formal_credit=0))
        selected=[p for p in pairs if p['a_id']==i]
        require(len(selected)*2==len(raw),'missing result')
        opposed=Counter(p['result']for p in selected)
        guidance=prior[i]['needed'] if i not in NEW else ask(i)
        if i=='A-116':guidance='按参考版的可分配量和对齐约定核实统计范围，不能仅凭输出差值判断错误'
        if i=='A-023':guidance+='。保留同档日志去重后 '+bridge[i]['distinct_bound_logs']+' 个，逐次核识别范围'
        cases.append(dict(a_id=i,comparisons=len(selected),same_client=sum(p['same_client']for p in selected),
             distinct_public_clients=len({v['client']for v in raw if v['role']=='public'}),
             distinct_private_clients=len({v['client']for v in raw if v['role']=='private'}),
             **{name:opposed[name]for name in ['passed_identical','passed_different_output',
             'one_pass','neither_passed','compile_blocked']},requires_review=guidance,independent_decision='pending',credit=0))
    result=dict(cases=len(cases),pairs=len(pairs),events=len(events),same_client=sum(p['same_client']for p in pairs),
              categories=dict(Counter(p['result']for p in pairs)),independent_decisions=0,replayed=0,formal_credit=0)
    return {'observations.csv':table(events),'contract-clauses.csv':table(statements),'comparisons.csv':table(pairs),
          'review.csv':table(cases),'behavior.json':encoded(result)}
if __name__=='__main__':
    a=flags()
    fields=inspect() if a.private else (view(55,'observations.csv'),view(55,'contract-clauses.csv'))
    save(55,render(*fields),a.create)
    print(view(55,'behavior.json'))
