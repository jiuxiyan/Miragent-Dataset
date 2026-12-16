"""Materialize the local data and paired normal-regression release. Leave independent releases untouched."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from source_records import *
import enrol, measure, acceptance, materials, dataset as ds, reader, tempfile, sqlite3

RELEASE=ROOT/'releases'/ds.VERSION
LATEST=ROOT/'CURRENT.json'
STAGE=ROOT/'P5.72'
PROFILE=ds.PROFILE_ZH
PRIMARY={'ordinary_match':'两端原始输出匹配','ordinary_difference':'仅解释器前缀不同','check_pass':'双端类型检查通过',
         'blocked':'至少一端构建受阻'}
COVER={'normal':'常规操作','prior_public':'既有正常用法','prior_public_adapter':'既有用法与接口适配','limited':'局部观察'}
SOURCE={'project':'原工程','builder_only':'仅构建器记录','no_binding':'缺非空入口'}
TRACK={'compile':'编译差分','runtime':'运行期'}

def collect():
    applications=keyed(measure.STORE_RESULTS/'effective.csv')
    selected={(q['a_id'],q['side']):q for q in load(measure.STORE_RESULTS/'endpoints.csv')}
    trial={(q['a_id'],q['side']):q for q in load(acceptance.REPORT/'observations.csv')}
    historical=keyed(materials.STAGE/'role-coverage.csv')
    descriptions=keyed(STAGE/'usage.csv')
    require(all(set(m)==set(ordered())for m in (descriptions,historical,applications)),'record coverage')
    records=[]
    for r in enrol.admitted(114):
        i=r['a_id']
        a=applications[i]
        previous=historical[i]
        roles={k:int(previous[k])for k in ds.BASIS}
        roles['role_set']=previous['role_set']
        require(descriptions[i]['client']==a['client_sha256'],'wrong observation purpose')
        ops=dict(scope=ds.PROTOCOL,eligible=True,profile=a['selected_profile'],coverage=a['coverage'],
                 observation=descriptions[i]['observation'],adapter=a['adapter'],client=a['client_sha256'],
                 expected_native=a['observed_sha256'],pair_proof=a['pair_proof'],behavior_review=flag(a['behavior_review']),
                 agreement=a['ordinary_agreement'],attempt_pairs=1+int(a['extra_pairs']),endpoints={})
        for s in SIDES:
            e=selected[i,s]
            v=trial[i,s]
            require(e['pair_proof']==a['pair_proof']and e['receipt']==v['selected']and
                    e['profile']==v['profile']==a['selected_profile']and v['outcome']=='match' and
                    v['observed']==e['observed']==a['observed_sha256'],'bad selection')
            ops['endpoints'][s]=dict(archive=e['archive'],environment=e['environment'],lock=e['lock'],graph=e['graph'],
                adapter=e['adapter'],selected=e['receipt'],acceptance=v['receipt'],result=v['outcome'],
                observed=v['observed'],at=v['at'])
        rec=dict(**r,normal=ops,materials=roles)
        rec['frozen_sha256']=ds.fixed(rec)
        records.append(ds.validate_row(rec))
    return records

def normal(rows):
    return [dict(a_id=r['a_id'],case_id=r['case_id'],isolation_group=r['isolation_group'],track=r['track'],
       crate=r['crate'],old_version=r['endpoints']['old']['version'],reference_version=r['endpoints']['reference']['version'],
       profile=r['normal']['profile'],client_sha256=r['normal']['client'],observation=r['normal']['observation'],
       coverage=r['normal']['coverage'],adapter=r['normal']['adapter'],agreement=r['normal']['agreement'],
       old_status=r['normal']['endpoints']['old']['result'],reference_status=r['normal']['endpoints']['reference']['result'],
       behavior_review=r['normal']['behavior_review'],internal_technical=r['internal_technical'],independent_approval=False,
       frozen_sha256=r['frozen_sha256'])for r in rows]

def groups_and_holds(index):
    missing=keyed(EX/'continuation/P5.47/missing.csv')
    sources=inventory()
    holds=[]
    groups=defaultdict(list)
    for i in sorted(IDS):
        v=sources[i]
        groups[v['isolation_group']].append(i)
        if i in index:
            continue
        require(i in missing and v['reason']=='no_original_entry'and int(v['unique_entries'])==0 and
                missing[i]['source_batch']==v['collection'],'unexplained omission')
        t=TASKS[i]
        holds.append(dict(a_id=i,case_id=t['case_id'],track=t['track'],isolation_group=v['isolation_group'],
             crate=t['crate'],old_version=t['version'],reference_version=t['reference_endpoint'],
             collection=v['collection'],reason=v['reason'],original_entries=0,
             admission_condition='补入与相同原编号及原批次绑定的非空入口和工程凭证，再做两端验证'))
    require(set(missing)=={v['a_id']for v in holds} and len(groups)==109,'unexpected source coverage')
    grouped=[dict(isolation_group=g,original_members=' '.join(li),
            admitted_members=' '.join(i for i in li if i in index),held_members=' '.join(i for i in li if i not in index),
            data_count=sum(i in index for i in li),internal_technical=sum(i in SCORES for i in li),usage='unknown')
            for g,li in sorted(groups.items())]
    return grouped,holds

def status(index):
    rows=[]
    origin=inventory()
    for i in sorted(IDS):
        t=TASKS[i]
        src=origin[i]
        held=i not in index
        r=index.get(i,{})
        z=r.get('normal',{})
        m=r.get('materials',{})
        flags=r.get('risks',[])
        notes=[]
        if held:
            notes.append('缺非空入口与原归属凭证')
        else:
            if z['behavior_review']:notes.append('保留原行为争议')
            if z['coverage']=='limited':notes.append('仅覆盖局部行为')
            if z['adapter']:notes.append('两版接口需适配')
            if 'incomplete_projection'in flags:notes.append('受控审阅副本待补')
            if 'builder_only'in flags:notes.append('缺原工程')
            if 'prior_evaluation_link'in flags:notes.append('有旧评测标识关联')
            elif 'prior_method_link'in flags:notes.append('有历史方法关联线索')
            if r['primary']=='blocked':notes.append('依赖补充构建配置')
            if not r['internal_technical']:notes.append('缺当前目标与单项维护校准')
            else:notes.append('限已核编译配置内部计分')
        rows.append({'原编号':i,'数据准入':'待补原件'if held else '已准入','轨道':TRACK[t['track']],'包名':t['crate'],
            '旧版':t['version'],'参考版':t['reference_endpoint'],'隔离组':src['isolation_group'],'原始批次':src['collection'],
            '入口依据':SOURCE[src['source_kind']],'直接绑定入口数':src['bound_entries'],
            '首轮结果':PRIMARY.get(r.get('primary'),'未纳入'),'生效配置':PROFILE.get(z.get('profile'),''),
            '旧版复跑':'未运行'if held else '匹配','参考版复跑':'未运行'if held else '匹配',
            '正常用法':z.get('observation',''),'覆盖类型':COVER.get(z.get('coverage'),''),
            '接口适配':z.get('adapter',''),'行为待核':''if held else '是'if z['behavior_review']else '否',
            '历史运行日志数':m.get('run_logs',''),'历史诊断数':m.get('diagnostic_reports',''),
            '历史功能测试数':m.get('functional_tests',''),'修复端记录数':m.get('fixed_arm_records',''),
            '内部技术计分':'是'if r.get('internal_technical')else '否','独立批准':'否',
            '组用途':'未知','模型放行':'否','使用限制':'、'.join(notes)})
    return rows

def artifacts():
    rows=collect()
    index={r['a_id']:r for r in rows}
    grouped,holds=groups_and_holds(index)
    summary=ds.summarise(rows)
    assets={'admitted.jsonl':reader.jsonl(rows),'normal.csv':table(normal(rows)),'groups.csv':table(grouped),
            'hold.csv':table(holds),'status.zh.csv':table(status(index)),'summary.json':encoded(summary)}
    for filename,path in {
       'internal_technical.csv':ROOT/'P5.68/internal_technical.csv',
       'attempts.csv':measure.STORE_RESULTS/'attempts.csv','endpoints.csv':measure.STORE_RESULTS/'endpoints.csv',
       'feedback.csv':measure.STORE_RESULTS/'followup.csv','history.csv':materials.STAGE/'role-coverage.csv',
       'acceptance.csv':acceptance.REPORT/'observations.csv'}.items():
        assets[filename]=original_bytes(path)
    require(rows==ds.validate_files(assets),'reader disagrees')
    db=sqlite3.connect(':memory:')
    try:
        require(ds.create_db(db,rows)==summary,'inconsistent SQLite consumer')
    finally:
        db.close()
    checkpoints=[load(folder/'checkpoint.json') for folder in enrol.blocks(114)]
    manifest=dict(schema=ds.SERIES,scope=SCOPE,version=ds.VERSION,
            source_snapshot=GIT_PARENT,policy_digest=sha(original_bytes(ROOT/'PLAN.md')),
            original_ids=len(IDS),admitted=len(rows),hold=len(holds),net=len(rows),
            stages=[dict(step=t['step'],added=t['added'],removed=t['removed'],active_hash=t['active_sha256'])
                    for t in checkpoints],files={k:sha(b)for k,b in assets.items()},
            last_acceptance_utc=max(e['at'] for r in rows for e in r['normal']['endpoints'].values()))
    assets['manifest.json']=encoded(manifest)
    pointer=encoded(dict(version=ds.VERSION,scope=SCOPE,manifest_sha256=sha(assets['manifest.json'])))
    return assets,pointer

def verify(create=False,private=False):
    require(not create or private,'freeze requires original evidence')
    if private:
        compare({ROOT/'P5.67'/k:v for k,v in schedule(source_scan()).items()})
        for n in STEPS:
            enrol.build(n,True)
        measure.verify(True)
        materials.verify(True)
        acceptance.verify(True)
    data,pointer=artifacts()
    if create:
        require(not LATEST.exists()and not LATEST.is_symlink() and not RELEASE.exists() and
                not RELEASE.is_symlink() and RELEASE.resolve()==RELEASE,'release exists')
        RELEASE.parent.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=RELEASE.parent)as work:
            stage=Path(work)/'staged'
            compare({stage/k:b for k,b in data.items()},True)
            checkdata,checkpointer=artifacts()
            require(data==checkdata and pointer==checkpointer,'non-repeatable data')
            stage.rename(RELEASE)
        compare({LATEST:pointer},True)
    compare({**{RELEASE/k:b for k,b in data.items()},LATEST:pointer})
    return ds.summarise(ds.open_release()[0])

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--create',action='store_true')
    p.add_argument('--private',action='store_true')
    a=p.parse_args()
    print(verify(a.create,a.private))
