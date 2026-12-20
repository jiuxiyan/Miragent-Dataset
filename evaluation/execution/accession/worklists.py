"""Prepare unsigned worksheets and an offline group navigator. Nothing here is a receipt or an attestation."""
from register import *
GROUP=keyed(view(61,'groups.csv'),'group',ids=GROUPS)
TRACE=keyed(view(61,'members.csv'),ids=IDS)
CURRENT=keyed(view(58,'active.csv'),ids=IDS)
ART=keyed(view(60,'effective-views.csv'))
HOLD=view(60,'remaining.csv')
BEHAVIOR=keyed(view(55,'review.csv'))
FOCUS=set(view(59,'summary.json')['by_check']['narrowed'])
COMPILE=keyed(view(50,'compiled.csv'))
WAVES=keyed(view(58,'sources.csv'),'source',ids=SOURCES)
USAGE_FIELDS=['方法与版本','使用时间与范围','采集与校准','提示调整','检索','示例','选模','调优','原始依据及定位','核实人','例外与待查项']
RUNTIME_FIELDS=['来源与版本绑定','实际配置','目标登记依据','两端目标回执','公开对照回执','私有回归回执','单题维护来源','实际工作树及读取','校准证据','待查项']
REVIEW_FIELDS=['事实依据','适用范围','未解决项','原始证据及定位']
def historical(i):
    d=TRACE[i];positive=lambda k:int(d[k])>0
    text=[]
    if positive('heldout_alias_rows'):text.append('留出集与实验日志均有别名'if positive('log_alias_objects')else '留出集有别名')
    elif positive('alias'):text.append('旧材料有别名')
    if positive('commit'):text.append('旧材料有登记的维护标记')
    for key,label in [('old','旧端'),('reference','参考端')]:
        if positive('exact_'+('ref'if key=='reference'else key)+'_src'):
            text.append(label+'对应源码相同')
        elif positive('declared_'+key):text.append(label+'版本相同，源码有差异')
        if positive('locked_'+key):text.append(label+'出现在依赖锁中')
    if positive('collection_prompt'):text.append('采集提示版本有引用')
    if positive('normalized_file'):text.append('文件比对有命中')
    require(bool(text)==positive('distinct_files'),'unreported overlap')
    return '，'.join(text)or '限定范围内未检出关联，仍须核实实际用途'

def priority(i):
    s=CURRENT[i]
    if i in COMPILE:return '先核全组用途、授权与回避，按更新后的范围办理实际交接'
    if s['G1']=='missing':return '补齐原采集批次的非空入口、原描述、工程与版本摘要绑定'
    if i in BEHAVIOR:return '独立核定合法前提、允许结果和适用范围，保留相反或未通过的观察'
    if i not in ART:return '逐文件核定可见范围和实际读取，保留尚不确定的原件'
    if not int(s['registered_targets']):return '核定目标的原件和登记归属，再核同配置回执及单题维护校准'
    return '优先核授权方同配置两端回执和逐题维护校准' if i in FOCUS else '核同配置回执和实际单题工作树、读取与校准'

def labels(i):
    x=CURRENT[i]
    links=TRACE[i]
    tags=[]
    if i in COMPILE:tags.append('编译预检')
    if links['priority']=='first':tags.append('首批成员')
    if i in cohort(51):tags.append('运行试点')
    if int(links['distinct_files']):tags.append('用途关联')
    if x['G1']=='missing':tags.append('缺原入口')
    if i in BEHAVIOR:tags.append('行为待裁')
    if i not in ART:tags.append('副本待核')
    if i in FOCUS:tags.append('构建对照')
    if i not in COMPILE and not int(x['registered_targets']):tags.append('缺目标登记')
    if i in ART and x['G1']!='missing':tags.append('入口与副本齐')
    return tags

def details(i):
    x=CURRENT[i];t=TRACE[i]
    limits=[d for d in HOLD if d['a_id']==i]
    readings='、'.join(str(d['file_number'])for d in limits)
    vis=('已有 '+ART[i]['files']+' 个文件的受控副本，未向模型放行' if i in ART else
          '文件序号 '+readings+' 待核。'+'。'.join(dict.fromkeys(d['action']for d in limits)))
    if i in COMPILE:
        check=COMPILE[i]
        runtime=f"三端预检 {check['checks']} 项，对应 {check['raw_receipts']} 份回执。维护端与参考端的依赖锁分列"
    else:
        runtime=('历史目标 '+x['registered_targets']+' 个，至少需覆盖目标 '+x['minimum_target_pairs']+
            ' 对、两类对照共 '+x['minimum_control_pairs']+' 对。同配置目标回执和单题维护校准仍缺')
    use_history=[]
    for k,s in [('prompt_recorded','留有采集提示版本'),('method_zero_reported','当次记录方法运行数为零'),
                ('consumer_untested','当时未测实际使用方'),('retrieval_restricted','当时限制检索和少样本可见性')]:
        if int(t[k]):use_history.append(s)
    prec='。'.join(use_history)or '未在这些字段中取得可直接采用的用途声明'
    reasons=[]
    if i in FOCUS:reasons.append('发行包变化与编译输入可对应，需另核单题校准')
    if i in BEHAVIOR:reasons.append('行为裁定仍缺独立依据')
    if i in COMPILE or i in cohort(51)or i in BEHAVIOR:reasons.append(ask(i))
    if i in ('A-061','A-094','A-078'):reasons.append('跨轨组逐题决定。另两题有真实的签认暂缓也可完成组内处置')
    if i not in ART:reasons.append('当前仍有 '+str(len(limits))+' 个文件待核')
    if x['G1']=='missing':reasons.append('按 '+batch(i)+' 追原始归属')
    if not reasons:reasons.append(ask(i))
    return dict(id=i,track=PLAN[i]['轨道'],group=x['group'],members=x['members'],batch=state(i),source=batch(i),
                tags=labels(i),next=priority(i),history=historical(i),earlier=prec,technical=runtime,view=vis,
                count=len(limits),issue='。'.join(dict.fromkeys(reasons)),usage='未知',decision='未签暂缓',
                origin='原件待补'if x['G1']=='missing'else '已定位，边界待核',files=int(ART[i]['files'])if i in ART else 0)

def worksheet_rows(cards):
    sources=[];uses=[];rulings=[];visibility=[];missing=[]
    for d in cards:
        i=d['id'];t=CURRENT[i]
        row={'原编号':i,'隔离组':d['group'],'轨道':d['track'],'原采集批次':d['source']}
        uses.append({**row,'同组全员':d['members'],'待核关联':d['history'],'历史说明':d['earlier'],
                     **dict.fromkeys(USAGE_FIELDS,'')})
        if i not in COMPILE:
            sources.append({**row,'本轮来源顺序':WAVES[d['source']]['wave'],'历史目标数':t['registered_targets'],
                '最低目标配对':t['minimum_target_pairs'],'最低对照配对':t['minimum_control_pairs'],
                '主批次':d['batch'],'优先材料':d['next'],**dict.fromkeys(RUNTIME_FIELDS,'')})
        if i in BEHAVIOR:
            rulings.append({**row,'观察配对':BEHAVIOR[i]['comparisons'],'需核事实':ask(i),
                '合法前提':'','允许结果':'',**dict.fromkeys(REVIEW_FIELDS,'')})
        if t['G1']=='missing':
            missing.append({**row,'原非空入口定位':'','原始描述':'','原工程与版本':'','摘要与归属依据':'','仍缺事实':''})
        for s in HOLD:
            if s['a_id']==i:
                visibility.append({**row,'文件序号':s['file_number'],'旧端读取':{'read':'有记录','unknown':'证据不足',
                    'not_observed':'未观察到'}[s['old_read']],'待核事实':s['action'],**dict.fromkeys(REVIEW_FIELDS,'')})
    first=[d for d in uses if TRACE[d['原编号']]['priority']=='first']
    require([len(x)for x in (first,uses,sources,missing,rulings,visibility)]==[16,120,116,6,17,15]and
         len({d['隔离组'] for d in first})==13 and len({d['隔离组']for d in uses})==109 and
         len({d['原采集批次']for d in sources})==48,'unbalanced worksheets')
    return {'first-usage.csv':first,'usage.csv':uses,'runtime.csv':sources,'missing.csv':missing,
            'behavior.csv':rulings,'visibility.csv':visibility}

def clean_table(rows):
    require(all(not str(s).lstrip().startswith(('=','+','-','@'))and '\x00'not in str(s)
                    for r in rows for s in r.values()),'unsafe worksheet content')
    return table(rows)

def web(cards):
    template=(HERE/'navigator.html').read_text(encoding='utf-8')
    data=json.dumps({'rows':cards,'columns':USAGE_FIELDS},ensure_ascii=False,separators=(',',':'),allow_nan=False)
    require(template.count('__DATA__')==1 and not re.search(r'https?://|fetch\s*\(|XMLHttpRequest|localStorage|<script[^>]*src=',template),
            'navigator has an external reference or persistence')
    safe=data.replace('&',r'\u0026').replace('<',r'\u003c').replace('>',r'\u003e')
    require(json.loads(safe)['rows']==cards,'data encoding changed')
    return template.replace('__DATA__',safe).encode('utf-8')

def render():
    cards=[details(i)for i in PLAN]
    tabs=worksheet_rows(cards)
    counts=Counter(x for r in cards for x in r['tags'])
    require(counts=={'编译预检':4,'首批成员':16,'运行试点':9,'用途关联':28,'缺原入口':6,'行为待裁':17,
            '副本待核':11,'构建对照':9,'缺目标登记':80,'入口与副本齐':103}and
         all(set(GROUP[r['group']]['members'].split())==set(r['members'].split())for r in cards)and
         all(not r[k]for r in tabs['usage.csv']for k in USAGE_FIELDS),'outdated snapshot or nonblank attestation')
    packet=[]
    for g,r in GROUP.items():
        members=r['members'].split()
        tech=[i for i in members if i in COMPILE]
        packet.append({'隔离组':g,'首轮核用途':'是'if r['first_wave']=='True'else '否',
            '成员':r['members'],'原编号数':len(members),'技术预检通过':' '.join(tech),
            '历史关联待核':r['referred'],'仍需逐题处置':' '.join(members),'需覆盖的来源':' '.join(sorted({batch(i)for i in members})),
            '当前组用途':'未知','认证授权':'未提供','实际交接数':0,'有效批准数':0,'当前冻结数':0})
    summary=dict(phase='P5.62',groups=len(packet),first=sum(t['首轮核用途']=='是'for t in packet),
        files={k:len(v)for k,v in tabs.items()},source_batches=len(WAVES),tag_counts=dict(counts),
        signed=0,delivered=0,admitted=0,active=0)
    return {**{k:clean_table(v)for k,v in tabs.items()},'groups.csv':clean_table(packet),'summary.json':encoded(summary),
            'index.html':web(cards)}

def private_index(create):
    root=DATA/'worklists'
    current=keyed(baseline_report()['rows'],ids=IDS)
    outputs={}
    for g,r in GROUP.items():
        members=r['members'].split()
        rows=[]
        for i in members:
            target=RECORDS/i
            actual=sha(original_bytes(target/'index.json'))
            require(current[i]['scope_sha256']==DEC[i]['scope_sha256']and actual==sha(original_bytes(STORE/'cases'/i/'index.json')),
                    'current scope changed')
            links={}
            for key,path,expected in [('method_index',DATA/'method-links'/(i+'.json'),int(TRACE[i]['distinct_files'])>0),
                  ('packet',target/'packet.bulk.json',i in COMPILE),
                  ('compile_index',DATA/'compile'/(g+'.json'),any(j in COMPILE for j in members))]:
                require(path.is_file()==expected and not path.is_symlink(),'different input scope')
                if expected:links[key]=dict(locator=path.relative_to(STORE).as_posix(),sha256=sha(original_bytes(path)))
            rows.append(dict(id=i,subject_index=actual,links=links,source=batch(i),
               known_scope_before_usage=DEC[i]['scope_sha256'],reviewer_only=ART[i]['review_digest']if i in ART else '',
               historical=historical(i),open_questions=details(i)['issue']))
        outputs[root/(g+'.json')]=encoded(dict(group=g,coverage=members,scope=SCOPE,items=rows,
                 purpose='offline_preparation_only',authority=None,delivered=False,accepted=False))
    compare(outputs,create)
    require(set(p for p in root.rglob('*')if p.is_file()or p.is_symlink())==set(outputs),'unknown internal worklist')
if __name__=='__main__':
    a=flags()
    pack=render()
    if a.private:private_index(a.create)
    save(62,pack,a.create)
    print(view(62,'summary.json'))
