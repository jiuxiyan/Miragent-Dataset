"""Build the operational index from actual positive-only endpoint receipts, retaining failed attempts."""
from source_records import *
import reader
from enrol import admitted, BATCHES
import field_probe as initial, followup as retry, ordinary, legacy_build as early, output_check

STAGE=ROOT/'P5.71'
STORE_RESULTS=STAGE/'measurements'
CONTROLS=ordinary.plans()
FIRST={(v['a_id'],v['side']):v for p in BATCHES.values() for v in load(ROOT/p/'feedback.csv')}
PAST={q['a_id']:q['assessment'] for n in range(29,37) for q in load(MAC/f'batches/P5.{n}/cases.csv')}
PURPOSE=dict(zip('A-078 A-091 A-094 A-066 A-024 A-026 A-072 A-069 A-003 A-051 A-053 A-054 A-080 A-081 A-022 A-104 A-082'.split(),
     ('迭代异步流并读取转换后的元素','整数按小端序写入缓冲区','立即就绪的值经过变换后取回',
      '构造含字符串与借用字段的记录','在固定区分配普通整数','分配并读取字符串和整数',
      '本机字节序整数往返','更新输入对象并查询结果','公开版本字段分解','比较两个短键的排序',
      '只检查文件格式枚举值','一次与分段散列的一致性','只检查初始化对象和尺寸','只检查标记类型约束',
      '反序列化正常整数数组','正常字符串序列化后取回','直方图记录计数')))

def sequence(i):
    names=['primary']
    if i in retry.RETRY or i in early.CASES:
        names.append('followup')
    if i in retry.SELECT:
        names.append('targeted')
    if i in early.CASES:
        names.append('linked')
    names.extend('client-'+n for n,rows in CONTROLS.items() if i in rows)
    return names

def capture(i,s,key):
    if key=='primary':
        row=initial.read_trial(i,s)
        return dict(a_id=i,side=s,step=key,profile='main',archive=row['archive'],environment=row['environment'],
                    lock=PINS[i,s]['lock_sha256'],graph=PINS[i,s]['graph_sha256'],manifest='',
                    client=row['client'],expected=row['expect'],observed=row['observed'],outcome=row['outcome'],
                    at=row['at'],parent='',supersedes='',adapter='',plan='',receipt=row['receipt'])
    if key.startswith('client-'):
        raw=ordinary.verify_one(i,s,CONTROLS[key[-2:]][i])
    elif i in early.CASES:
        raw=early.verify_one(i,s,key=='linked')
    else:
        raw=retry.verify_one(i,s,key=='targeted')
    return dict(a_id=i,side=s,step=key,profile=raw['profile'],archive=raw['archive'],environment=raw['environment'],
        lock=raw['lock'],graph=raw['resolved'],manifest=raw['manifest'],client=raw['client'],expected=raw['expected'],
        observed=raw['observed'],outcome=raw['outcome'],at=raw['at'],parent=raw['parent'],
        supersedes=raw.get('supersedes',''),adapter=raw.get('adapter',''),plan=raw.get('plan',''),receipt=raw['receipt'])

def verify_chain(r,seq,cks):
    i=r['a_id']
    require([x['step']for x in seq]==sequence(i),'lost attempt')
    start=seq[0]
    s=start['side']
    d=r['endpoints'][s]
    require(all(start[k]==d[k] for k in ('archive','lock','graph','client','environment',
             'at','observed','outcome','receipt')) and start['expected']==d['expect'] and
            start['profile']=='main' and not any(start[k]for k in ('parent','plan','manifest','adapter','supersedes')),
            'initial observation mismatch')
    baseline=start
    for pos,a in enumerate(seq):
        require(a['a_id']==i and a['side']==s and a['archive']==d['archive'] and
                all(reader.is_digest(a[t])for t in ('archive','environment','graph','lock','client','receipt')) and
                (not pos or reader.is_digest(a['manifest'])) and a['receipt']not in cks,'invalid attempt')
        cks.add(a['receipt'])
        key=a['step']
        if key=='primary':
            continue
        prev=seq[pos-1]
        require(a['at']>=prev['at'],'time order')
        if key.startswith('client-'):
            q=CONTROLS[key[-2:]][i]
            require(a['parent']==baseline['receipt'] and a['plan']==fingerprint(q) and
                    a['expected']==q['expected']and a['client']==q['client'] and
                    a['adapter']==(q['adapter'] if s=='reference' else '') and
                    a['profile']==('historical_llvm_box' if ordinary.box_enabled(i,q) else q['profile']) and
                    a['environment']==baseline['environment']and
                    ((a['lock']!=baseline['lock'])==ordinary.box_enabled(i,q)) and not a['supersedes'] and
                    (not prev['step'].startswith('client-') or prev['outcome']=='check_blocked'),
                    'wrong API observation')
        else:
            profile=('historical_llvm'if key=='linked'else early.PROFILE if i in early.CASES else retry.RETRY[i])
            env={'earlier_compiler':fingerprint(retry.ALT_ENV),'historical_llvm':early.COMBINED,
                 early.PROFILE:early.TOOL}.get(profile,ENV)
            require(a['profile']==profile and a['environment']==env and a['parent']==start['receipt'] and
                    not a['adapter'] and not a['plan'] and a['supersedes']==(
                    prev['receipt'] if key in ('targeted','linked') else ''),'profile binding')
            if a['supersedes']:
                require(prev['outcome']=='check_blocked' and all(a[k]==prev[k] for k in
                       ('client','manifest','lock','expected','archive')),'changed evidence during retry')
            if i in retry.CHECK_ONLY or i in early.CASES:
                require(not a['expected']and a['client']==sha(initial.EMPTY_CLIENT),'unexpected client')
            else:
                past=retry.past(i)
                require(reader.is_digest(a['expected']) and (i in retry.SUPPORT or all(
                        a['expected']==q['stdout_sha256']and a['client']==q['client_sha256']
                        for q in past)),'prior output')
            baseline=a
        require((a['outcome']=='check_blocked' and not a['observed']) or
               (a['outcome']=='check_pass'and not a['expected'] and not a['observed']) or
               (a['outcome']=='ordinary_match'and reader.is_digest(a['expected'])and
                a['observed']==a['expected']),'unexplained attempt')

def versions():
    return dict(main=ENV,earlier_compiler=fingerprint(retry.ALT_ENV),dated=early.TOOL,
                dated_llvm=early.COMBINED,dated_binary_hashes=early.BIN_HASH,linkers=early.LINKERS,
                dated_dependency_cut=early.DAYS,host=HOST)

def describe(i):
    if i in ordinary.INITIAL:
        q=ordinary.INITIAL[i]
        return q['purpose'],q['coverage']
    if i in PURPOSE:
        return PURPOSE[i],'limited' if i in retry.LIMITED else 'prior_public'
    return PAST[i],'prior_public'

def render(allrows,logs):
    ordinary.planned()
    observed=keyed(output_check.PROOF/'cases.csv')
    required=[(r['a_id'],s,name)for r in allrows for s in SIDES for name in sequence(r['a_id'])]
    require([(q['a_id'],q['side'],q['step'])for q in logs]==required,'trials are incomplete')
    groups=defaultdict(list)
    for row in logs:
        groups[row['a_id'],row['side']].append(row)
    cks=set()
    latest=[]
    profiles=[]
    fedback=[]
    for r in allrows:
        i=r['a_id']
        chains={s:groups[i,s]for s in SIDES}
        for seq in chains.values():
            verify_chain(r,seq,cks)
        for a,b in zip(*chains.values()):
            require(all(a[k]==b[k]for k in ('step','profile','client','expected','environment')),'unpaired inputs')
        ends={s:seq[-1]for s,seq in chains.items()}
        a,b=ends.values()
        proof='exact'
        if i in observed:
            require(len(sequence(i))==1 and flag(observed[i]['native_pair_equal']),'unpaired primary output')
            proof='driver_only' if observed[i]['agreement']=='driver_only' else 'exact'
        require(a['observed']==b['observed'] and reader.is_digest(a['observed']) and
           all(x['outcome']==('ordinary_difference' if proof=='driver_only' else 'ordinary_match')
               for x in ends.values())and (a['expected']==a['observed'])==(proof=='exact'),
           'release needs a matching normal pair '+i)
        purpose,coverage=describe(i)
        first_problem=r['primary']=='blocked'
        repeat=len(sequence(i))-1
        compound=fingerprint([r['row_sha256'],*chains.values(),proof])
        latest.append(dict(a_id=i,group=r['isolation_group'],track=r['track'],primary=r['primary'],
            selected_profile=a['profile'],selected_step=a['step'],initially_blocked=first_problem,
            extra_pairs=repeat,coverage=coverage,adapter=b['adapter'],purpose=purpose,
            ordinary_agreement=proof,behavior_review=i in BEHAVIOR,internal_technical=r['internal_technical'],
            client_sha256=a['client'],observed_sha256=a['observed'],pair_proof=compound))
        profiles.extend(dict(**v,agreement=proof,pair_proof=compound)for v in ends.values())
        for seq in chains.values():
            for v in seq:
                if v['outcome'] not in ('ordinary_match','check_pass'):
                    code=('driver_prefix' if v['outcome']=='ordinary_difference' else
                         'primary_build' if v['step']=='primary'else 'select_one_binary' if i in retry.SELECT else
                         'old_linker' if v['step']=='followup' else 'client_method' if i=='A-062' else
                         'optional_features' if v['step']=='client-01' else 'type_inference')
                    fedback.append(dict(a_id=i,side=v['side'],step=v['step'],classification=code,
                         receipt=v['receipt'],retained=True,usable_receipt=seq[-1]['receipt']))
    summary=dict(original_cases=len(allrows),new_cases=0,removed=0,normal_pairs=len(latest),normal_endpoints=len(profiles),
        unique_controls=len({q['client_sha256']for q in latest}),primary=reader.summary(allrows),
        checked_profile_pairs=len(logs)//2,receipt_count=len(cks),results=dict(Counter(v['outcome']for v in logs)),
        recovery_from_primary=sum(v['initially_blocked']for v in latest),
        selected_profiles=dict(Counter(r['selected_profile']for r in latest)),
        selected_control_depth=dict(Counter(v['coverage'] for v in latest)),
        using_adapter=sum(bool(q['adapter'])for q in latest),disputes_retained=len(BEHAVIOR),
        agreement=dict(Counter(q['ordinary_agreement']for q in latest)),
        feedback=dict(Counter(q['classification']for q in fedback)),
        method_runs=0,independent_approval=0,model_release=0)
    return {'attempts.csv':table(logs),'effective.csv':table(latest),'endpoints.csv':table(profiles),
            'followup.csv':table(fedback),'environments.json':encoded(versions()),'summary.json':encoded(summary)}

def verify(private=False,create=False):
    require(not create or private,'source receipts required')
    output_check.verify(private)
    rows=admitted(114)
    logs=[capture(r['a_id'],s,step)for r in rows for s in SIDES for step in sequence(r['a_id'])]if private else load(
         STORE_RESULTS/'attempts.csv')
    compare({STORE_RESULTS/k:b for k,b in render(rows,logs).items()},create)
    return load(STORE_RESULTS/'summary.json')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--create',action='store_true')
    p.add_argument('--private',action='store_true')
    args=p.parse_args()
    print(verify(args.private,args.create))
