"""Chinese review ledger derived from the checked P5.48 snapshot; it contains no runnable inputs."""
from final_status import *

VIEWS={'prior':'沿用，未放行','revision':'本轮修订，未放行','additional':'本轮新增，未放行','incomplete':'待补'}
NORMAL={'review_pending':'核正常契约与私有回归价值','prior_dispute':'原分歧待裁定',
        'repeated_miri':'补充解释器两轮一致，范围待审','missing_original':'缺原入口',
        'prechecked':'通过程序预检','library_compile_blocked':'库编译受阻，未运行',
        'assertion_differs':'两端断言相反，待裁定','native_only':'仅本机两轮一致，解释器受限',
        'output_differs':'断言通过但输出不同，待裁定'}
PROJECTS={'':'','matched_program_output':'补充观察输出相符','metadata_only':'仅核元数据','incomplete':'补充编译受阻'}
READ={'packet':'已纳入技术包','main':'主配置有线索','original_lock':'原锁有线索',
      'both':'主配置与原锁均有线索','none':'缺两端对应线索'}
COHORT={'unregistered':'无三类登记','target_only':'仅目标','three_kinds':'三类均登记',
        'two_controls':'两类正常对照','public_only':'仅公开对照'}
QUESTION={'document_inclusion':'文档引入','tests_or_examples':'测试或示例','file_scope':'文件归属',
          'identifier':'标识','context':'上下文','test_scope':'测试边界','empty':'原文件或过滤结果为空','second_parser':'语法复核'}

def localized():
    rows=index()
    validate_index(rows)
    require(table(rows)==(END/'final.csv').read_bytes(),'historical ledger changed')
    high={r['a_id']for r in load(END/'runtime-priority.csv')}
    output_rows=[]
    for r in rows:
        i=r['a_id']
        t=TASKS[i]
        pre=r['technical']=='True'
        output_rows.append({'原编号':i,'库名':t['crate'],'旧版':t['version'],'参考端版本':t['reference_endpoint'],
            '轨道':'编译差分'if r['track']=='compile'else '运行期','技术预检':'通过'if pre else '缺件',
            '正式冻结':'否','可送审':'否','实际交接':'无','独立决定':'未签暂缓',
            '后续重点':'首批编译'if pre else '优先运行'if i in high else '原件追踪'if i in SIX else
                 '待裁定'if r['independent_clarification']else '',
            '本轮优先核查':r['priority_check'],'责任角色':r['next_role'],'原首要问题':r['baseline_gap'],
            '隔离组':r['group'],'同组其他编号':ROSTER[i]['also_check_usage'],
            'G1 原始入口':'缺失'if r['G1_entry']=='missing'else '已定位，边界待独立核定',
            'G2 受控审阅副本':VIEWS[r['G2_review_copy']],'受控审阅文件数':r['withheld_files'],
            '剩余可见范围疑点':'、'.join(QUESTION[k]for k in r['remaining_visibility'].split()),
            'G3 同配置目标':'编译差分预检通过'if pre else '缺两端成对回执',
            'G4 正常行为与回归':NORMAL[r['G4_review']],
            'G5 单题维护校准':'通过程序预检'if pre else '缺完整校准','维护与编译读取关系':READ[r['read_evidence']],
            'G6 整组用途':'未知','P5.44 主批候选参考工程数':r['reference_candidates'],
            'P5.44 扩展核验':PROJECTS[r['additional_normal']],'原第四版状态':r['original_status'],
            '历史登记':COHORT[r['prior_cohort']],'主阶段':r['phase'],'批次':r['batch'],
            '采集批次':r['source_batch'],'另见早期批次':r['other_batches'],'证据索引':'continuation/'+r['evidence']})
    require(len(keyed(output_rows,'原编号',IDS))==120 and
        all(not str(value).lstrip().startswith(('=','@','+','-'))for row in output_rows for value in row.values()),
        'invalid table values')
    return table(output_rows)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--create',action='store_true')
    a=p.parse_args()
    output(48,{'status.zh.csv':localized()},a.create)
    print('Chinese ledger',len(IDS))
