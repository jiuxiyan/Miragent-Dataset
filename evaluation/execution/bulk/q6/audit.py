"""Reconcile Q6 exception cases. Never run historical code."""
from pathlib import Path
from provenance import EX, BULK, keyed, load, require, select, run


def further(m):
    require({i:x['unique_projection'] for i,x in m.items() if x['unique_projection']} ==
            {'A-078':3,'A-012':1,'A-021':1,'A-035':1,'A-085':1}, 'review the changed Q6 projections')
    require(m['A-067']['same_entry_across_sides'] == 3 and m['A-096']['other_views'] == 1
            and not m['A-045']['instances'], 'Q6 project roles')
    logs = keyed(EX/'admission/extension/coverage/logging.csv', 'side', ids=['old','reference'])
    views = keyed(select('bulk/deps/views.csv', 'A-067'), 'binding', ids=logs)
    require(all(views[s]['result']=='filtered_metadata_matched' and
                views[s]['active_registry_packages']=='8' and
                views[s]['active_pins_digest']==logs[s]['registry_set']==logs['old']['registry_set'] and
                logs[s]['client_to_log']=='1' and logs[s]['metadata_only']=='1' for s in views)
            and logs['old']['subject_to_log']=='1' and logs['reference']['subject_to_log']=='0',
            'A-067 logging boundary')
    b = load(EX/'next/remaining/recovery/builder.csv')
    require(len(b)==4 and {(x['arm'],x['configuration']) for x in b} ==
            {(a,c) for a in ('old','reference') for c in ('descriptor','alternate')}
            and all(x['consumer_verified']=='no' and x['new_run']=='no' and
                    x['matching_step_receipts']=='3' and x['output_slots']=='6' for x in b),
            'A-045 builder evidence')
    for i, counts in [('A-012',(1,0,0)),('A-021',(1,0,0)),('A-035',(2,2,2)),('A-085',(1,0,0))]:
        records = select('p4/materials/receipts.csv', i)
        require(all(x['scope']=='builder' for x in records) and
                tuple(sum(x['endpoint']==s for x in records) for s in
                      ('old','reference','old_overlay'))==counts, i+' endpoint roles')
    compile_rows = select('admission/extension/coverage/bindings.csv','A-078')
    require(len(compile_rows)==2 and all(x['locks']=='3' and x['pin']=='0.1.1' for x in compile_rows),
            'A-078 pin')
    require(set(keyed(EX/'p5/compile/cases.csv'))=={'A-075','A-078','A-082','A-119'}, 'compile population')


def prepare(m):
    def seen(i):
        x = m['A-%03d'%i]
        return f"核验 {x['verified_objects']} 个对象，旧端 {x['old_views']} 个视图，参考清单候选对应其中 {x['unique_projection']} 个"
    return {
        'A-078':(seen(78),'两端各三份锁均选 pin-utils 0.1.1，索引已齐，八项归档仍缺。三个视图对应两个登记目标。',
                 '编译依赖原包和两端同配置核验','按两端锁核对八项准确归档与实际选择，A-061、094 同组核用途，分开复核运行期和编译轨。'),
        'A-067':('核对两端原锁、限定平台选中图和日志依赖边','两端各选八包，三份入口摘要跨端相同。客户端均依赖日志库，仅旧版主体有直接日志边。',
                 '库与客户端日志副作用尚未区分','限定 macOS arm64，分开核日志来源、可观察行为及允许差异，补工作树记录。与 A-118 同组核用途。'),
        'A-045':('核验原件索引和两套配置的四份构建器回执','十二项步骤和二十四路输出已登记，现有入口没有同原件的上级工程清单。',
                 '原工程与实际消费者归属','向原采集方核实消费进程所读工程、原始清单和锁，不能以构建器回执替代。'),
        'A-012':(seen(12),'同原件中的清单及已索引 Rust 文件相符。仅旧端有一份构建回执并带预期标记。',
                 '参考端真实过程回执','确认该清单所指工程的实际消费记录，按同配置核对参考端阶段和判据。'),
        'A-021':(seen(21),'两处旧端记录归为同一视图。参考清单有同内容文件线索，旧端仅一份构建回执，退出值不能解释原因。',
                 '双端过程归因与可见范围','按工程和阶段追溯原回执，分别核实公开视图及四份不同摘要的控制材料。'),
        'A-035':(seen(35),'已有旧端和参考端各两份构建回执，另两份属于旧端覆盖版本。只有一组候选文件对应关系，未认证工作树。',
                 '实际读取的工程及独立正常断言','分开原工程和修改副本，核对两端来源、执行范围与正常契约。'),
        'A-085':(seen(85),'一份旧端构建回执，缺参考端结果。前次有两份身份不合的审核材料，不纳入该题证据。',
                 '参考端回执与材料身份','确认候选清单与本题实际执行环境的关联，核对两项控制材料及并发适用条件。'),
        'A-096':(seen(96),'另有一份变体。两组额外内联参考清单无直接客户端对应，原控制指针仍在入口集合内。',
                 '直接参考工程与控制角色','核对变体范围和直接参考工程身份，拆分目标与正常断言，复核输入提示。')}


if __name__ == '__main__':
    run(6, Path(__file__).resolve().parent, prepare, further)
