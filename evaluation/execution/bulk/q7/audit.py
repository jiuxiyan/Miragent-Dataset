"""Q7 evidence review. No Rust execution, approvals or diagnostics."""
from collections import Counter
from pathlib import Path
import sys
from missing import check, lookup
from provenance import BULK, EX, SOURCES, cohort, keyed, load, require, run, select

SITE = Path(__file__).resolve().parent
SOURCES.extend([SITE/'missing.csv',EX/'admission/extension/behavior/contract.json',
                EX/'p4/controls/held.json',EX/'next/remaining/recovery/cases.csv'])


def further(m):
    candidates = {i:v['unique_projection'] for i,v in m.items() if v['unique_projection']}
    require(candidates=={'A-082':3,'A-089':1,'A-112':1,'A-032':1,'A-003':1,'A-023':1,'A-048':5},
            'reassess projection candidates')
    require(m['A-048']['distinct_manifest_pairs']==11 and m['A-048']['exact_manifest_pairs']==5,
            'changed A-048 coverage')
    q = cohort(7)
    groups = Counter(r['batch'] for r in q.values())
    require([groups['Q7-'+str(j)] for j in range(1,14)]==[5,4,3,5,4,4,4,4,5,2,4,3,3],
            'Q7 batch scope')
    for i,r in m.items():
        n = int(q[i]['batch'].split('-')[1])
        if 4<=n<=8:
            require(r['reference_views']==0 and r['old_views']+r['other_views']>=1, i+' lineage')
        if 9<=n<=11:
            require(r['reference_views'] and r['old_views'], i+' paired views')
        if n==11:
            require(r['same_entry_across_sides']==1 and r['different_controls']==0, i+' control role')
        if n>=12:
            require(r['instances']==r['entry_ids']==r['different_controls']==0, i+' missing entry')
    for i,expected in [('A-060',2),('A-066',2),('A-094',2),('A-032',1)]:
        rows = select('bulk/deps/views.csv',i)
        require(len(rows)==expected and all(r['result']=='package_bytes_absent' and
                r['lock_unchanged']=='yes' for r in rows), i+' dependency state')
    require(sum(r['result']=='not_run_name_conflict' for r in select('bulk/deps/views.csv','A-059'))==2,
            'A-059 conflict')
    contract = load(EX/'admission/extension/behavior/contract.json')
    require(contract['same_interface'] is False and contract['semantic_equivalence']=='unconfirmed'
            and contract['cause']=='undetermined','A-036 semantic status')
    def controls(i):
        items = select('admission/v1-candidate.3/scenarios.csv',i)
        require(all(s['scoring']=='no' for s in items), i+' scoring status')
        return Counter((s['role'],s['observations']) for s in items)
    for i in ('A-008','A-112'):
        require(controls(i)=={('legal_control','matched'):1, ('private_regression','matched'):1},
                i+' control records')
    require(controls('A-036')=={('legal_control','compile_failed'):1,('legal_control','matched'):1,
            ('private_regression','old_matched_reference_assertion_mismatch'):1}, 'A-036 observations')
    require(controls('A-082')=={('compile_target','accepted/rejected x3'):2},'A-082 stages')
    obs = load(EX/'next/remaining/recovery/observation.json')
    require(obs['confirmed_cause'] is None and obs['mappings_to_archived_clients_verified']==0 and
            obs['old_stage_exits']==[0,0,1] and obs['reference_stage_exits']==[0,0,0], 'A-089 observations')
    checks = keyed(load(EX/'p4/controls/held.json')['individual_runs'],'side',ids=['old','reference'])
    for side, row in checks.items():
        require([e['exit_code'] for e in row['phases']]==obs[side+'_stage_exits'] and
                [e['stage'] for e in row['phases']]==obs['stage_order'], 'A-089 phase history')
    check(load(SITE/'missing.csv'))


def prepare(m):
    q = cohort(7)
    out = {}
    def add(k, conclusion, gap, todo):
        i = 'A-%03d' % k
        x = m[i]
        require(i not in out, 'duplicate review')
        b = int(q[i]['batch'].split('-')[1])
        if b>=12:
            source = f"{q[i]['source_batch']}，核同题索引、来源批次与历史摘要"
        elif 9<=b<=11:
            source = f"旧端 {x['old_views']} 个视图、参考端 {x['reference_views']} 个，共有 {x['same_entry_across_sides']} 个跨端相同入口摘要"
        elif 4<=b<=8:
            source = f"{x['verified_objects']} 个对象，旧端 {x['old_views']} 个视图，额外直接参考清单 {x['extra_ref_direct']} 组"
        else:
            source = f"核验 {x['verified_objects']} 个对象、{x['instances']} 处工程记录"
            if int(q[i]['listed_missing_pins']):
                source += '，比对 '+q[i]['listed_missing_pins']+' 项历史缺件'
        out[i] = (source,conclusion,gap,todo)

    add(8,'现有两类正常对照匹配。唯一旧视图无对应直接参考清单，历史 UI 期望不替代逐次观察。',
        '原始过程与参考工程来源','分开核实默认特性下的对照范围及目标双端记录，复查脱敏说明。')
    add(36,'保留早期编译失败、公开对照匹配与补充回归参考端断言不符三项记录。接口语义尚未确认。',
        '正常行为契约分歧','独立核对接口适配、时效前提和查询对状态的影响，分开裁定两种观察。')
    add(82,'三个旧视图有同原件候选对应。索引已齐，parking_lot和其他原包仍缺。历史合法检查采用宽松配置。',
        '编译依赖及弱化配置','按实际特性与平台补 parking_lot 0.11.2 等准确归档，单独复核两项主场景和合法检查范围。')
    add(89,'两份旧视图中一份有附加清单对应。两端解析与检查一致，解释阶段退出状态分别为 1 和 0，未能绑定到同一客户端。',
        '历史分歧的身份与阶段归因','核实两端的客户端、配置和原始观察，保留未知原因。')
    add(112,'两组直接参考清单中找到一组与旧视图的已索引文件相符。公开对照与补充回归均匹配，仍无目标归属确认。',
        '参考工程实际使用证据','按两个历史场景分别核对工程、阶段和正常回归独立性。')
    add(60,'唯一缺项的索引已补。两侧原锁元数据查询都转为缺原包。可选依赖的实际选中范围尚未确认。',
        '按锁获取准确依赖归档','核对 anyhow 1.0.105 原包及目标特性下的选中图，另核构建脚本。')
    add(94,'两侧索引复核通过，原锁查询均卡在原包。两侧共缺一项，旧侧另缺两项。',
        '双端准确依赖归档','先补 pin-utils 0.1.1，再核旧端两个精确版本。A-061、078 同组用途联查。')
    add(59,'两份视图的根包名均不匹配。不同版本选中的依赖不同，索引齐全仍不足以确认归属。',
        '原工程名称与锁冲突','先确认两套清单与根包映射，再核各自的依赖版本和平台范围。')
    add(66,'两端各缺五项，交集三项。索引已齐，两侧原锁元数据查询都缺原包。',
        '各端宏依赖原包','按版本分开核对宏包与其传递依赖，补齐摘要匹配的七项归档。')
    add(32,'旧视图找到额外参考清单对应，旧端原锁查询仍缺原包。原缺项中三项仅见于其他平台路径。',
        '旧端依赖与参考工程认可','按目标平台复核直接和传递依赖，独立确认参考清单及读取树。')
    add(53,'三份旧端和三份修改变体均为内联视图。索引已齐，四个缺项中三个仅见于可选压缩特性。',
        '内联清单与特性归属','核历史特性，区分必需依赖和压缩分支，保留变体边界。')
    add(69,'一份旧端内联视图。缺项中五十五项仅经开发依赖、十八项经附加特性、九项有普通路径。未确认实际构建选择。',
        '内联工程和依赖范围','先核清单与保留测试，核对九项普通路径，再决定附加特性和开发依赖范围。')

    add(3,'补查得到同原件参考清单对应。两份控制中一份与入口重合，余一份待复核。',
        '参考工程认可和模式可比性','核实原配置与借用模型，移除重叠材料后复核独立的正常结果。')
    add(16,'两份入口摘要同属一个旧视图，一份候选控制有不同摘要。已有参考发行归档，没有参考工程记录。',
        '同场景的参考工程','核对两份入口的分工和原工程版本，分开补正常断言与回执。')
    add(18,'旧版有撤回标记，三个本地替换包仅见于旧端。缺直接参考清单。',
        '历史本地替换与参考工程','保留原版发行摘要，核清本地依赖和共同接口下的两种正常配置。')
    add(23,'有同原件参考清单对应。版本横跨主版本，验证端点未证明是首次修复版本。',
        '跨版本适用范围','复核共同接口及正常结果的长度、顺序和元素值，另审输入提示。')
    add(33,'只有一份旧入口。参考发行包来自补充来源，缺原始参考工程和逐次阶段依据。',
        '补充发行包到历史工程的归属','核实原工程、锁和版本，独立核定唯一候选控制的适用范围。')
    add(46,'同一旧工程有两份入口摘要，未获得参考清单。一项不同摘要的控制不能证明双端行为。',
        '参考工程及场景边界','核清两个入口与原场景的关系，分列相应版本的阶段回执。')
    add(48,'五个旧视图与四组额外直接参考清单形成十一组初步对应，按全部已索引 Rust 文件核对后剩五组。十四项控制待分工。',
        '多视图的任务边界','按原始配置和适用范围归并，核准参考工程与正常结果，不能按视图数量计分。')
    add(50,'一份旧视图涉及三个本地替换包。参考工程和拒绝阶段未确认。',
        '替换来源和异常契约','核对原依赖及参考清单，分别审查正常操作后状态、拒绝后状态与异常处理。')
    add(51,'单一旧视图有一项不同摘要的候选控制。补充的参考发行归档没有工程级关联。',
        '参考工程与结果归属','按原始版本和环境补齐参考清单及两端观察，保持对照独立。')
    add(52,'一份旧端入口和一项不同摘要的控制。参考发行归档可定位，缺同题参考视图。',
        '直接参考清单与过程依据','确认该题工程与阶段记录，在同配置下核对合法结果。')
    add(58,'内联旧端和一个变体分开保留。另有内联参考清单，缺确认其与原视图关系的材料。',
        '内联场景及变体归属','与 A-010、030 联查用途，按各版本对核定两个历史场景的对应关系。')
    add(61,'额外直接清单均未通过入口位置及参考源码角色核对。两项控制中一项与入口同摘要。',
        '参考工程与控制重合','移除重叠材料，核参考结果和正常调度行为。与 A-078、094 同组审查。')
    add(79,'额外清单未能与旧端入口严格对应。历史摘要缺明确主诊断身份。',
        '参考工程和诊断归属','查原记录的主体、配置与完整阶段，分别审查正常接口行为。')
    add(81,'两份视图均因目标本地替换而归属不明。清单相同不能确认两端实际使用的源码。',
        '两端替换包与读取树','先核各自的版本和实际加载内容，再核合法后端行为。')
    add(86,'已有两个旧视图、四项入口摘要，缺直接参考工程。辅助构建失败与参考阶段须分开记录。',
        '参考端阶段及工程','按两个历史场景分别确认工程、主结果和正常断言。')
    add(88,'一份内联旧端和一份变体，两套内联参考清单均未确认为原工程对应。',
        '修改变体与真实参考端的区分','核原始测试声明，分别审查正常完成、异常恢复和资源清理。')
    add(98,'单一旧入口，未见独立正常控制或参考视图。重复材料未形成新工程。',
        '参考端与独立正常对照','补本题原工程及正常对象生命周期判据，关联实际回执。')
    add(103,'三份入口摘要。唯一测试与入口重合，内联参考清单不能直接替代原客户端。',
        '重叠控制和参考工程','分离独立合法断言，核对原始工程身份及模型可见范围。')
    add(104,'两份入口摘要。唯一测试与入口重合，历史参考标记不能证明执行阶段。',
        '独立控制与阶段证据','确认参考工程，分开审查合法断言、目标记录和可见提示。')
    add(115,'唯一视图只具路径提示，缺原锁且涉及十一个本地依赖名。两端均未正式归属。',
        '原锁与本地依赖版本','补原锁和包摘要。若只有重建材料，单列来源并复核合法顺序和清理。')
    add(120,'一项旧入口，补充参考发行包未附可核对的同题工程。无可独立归属的控制。',
        '参考视图与正常契约','核实原始工程和正常行为的来源，确认输入脱敏范围。')

    add(10,'两份入口摘要在两端均出现。各端本地替换集合不同，额外直接参考清单未通过入口核对。',
        '依赖替换造成的行为可比性','与 A-030、058 联查用途，按版本核实替换和正常队列顺序。')
    add(24,'两份入口摘要跨端一致，另有一份修改变体。本地替换和解释器配置影响可比范围。',
        '变体与正常行为判据','区分原工程与变体，核实各端的替换来源、配置和合法读写。')
    add(80,'四项入口摘要跨端一致。已有两端元数据，三项候选控制的合法初始化前提未确认。',
        '合法输入的初始化契约','先核准初始化及后置状态，再判断每项控制能否独立检验退化。')
    add(83,'五项入口摘要跨端一致。两端有本地依赖替换，实际解析与读取范围未绑定。',
        '本地替换与合法操作范围','记录各端替换包的真实来源，分别核定所有权操作和正常状态。')
    add(101,'四项入口摘要跨端一致，归档与原锁已有核对记录。构建脚本尚待复核。',
        '构建步骤及行为契约','核定构建副作用、合法数值结果和预期异常的发生阶段。')
    add(1,'尽管有两个旧视图和一个参考视图，入口集合没有共同摘要。正常对照标记不能确定目标逐次结果。',
        '参考结果与场景对应','按各端原始工程核实入口差异和逐次记录，独立判断两侧是否同一任务。')
    add(6,'两份入口摘要中一份在两端相同。旧端元数据绑定可核，未找到可配对的目标回执。',
        '逐次参考回执','区分两项入口角色，补同场景各端实际阶段记录，另核候选控制。')
    add(44,'同一入口在双端工程出现。已索引对象不含独立正常控制，目录对应无法确定正常预期。',
        '正常行为及独立控制来源','补充同一契约下的公开正常断言与独立回归，核对原始阶段记录。')
    add(106,'两端共享一项入口摘要。相同材料多次入档，仍无不同摘要的正常控制。',
        '独立正常控制及可见范围','核实适用范围与脱敏结果，补两类正常对照的来源与判据。')
    add(109,'两端各有一份已归属视图，只有一项共同入口，无正常控制可独立归属。',
        '控制身份与回归独立性','明确可观察的正常结果，独立审查补充回归能揭示的退化。')
    add(111,'双端同入口。另两题的指针后缀碰撞不改变原归属，未见独立正常控制。',
        '完整身份链和控制角色','保留既有归属，分别补独立控制及原工程双端回执，不跨题转用。')

    add(2,'历史三项不可用记录保留。本次按三项摘要查原件索引及本机对象均未命中。',
        '本批独立历史工程','由采集方核验该批原始描述、输入绑定和非空入口。新来源到达后再复查。')
    add(4,'有参考发行归档，历史三项不可用记录保留。三项精确摘要均未命中。',
        '本批原工程与入口','按原批和版本追溯工程记录，不将参考发行包当作历史入口。')
    add(28,'已有参考归档。历史候选摘要仍归 A-111，六十五份多题声明不能确定本题入口。',
        '独立来源及可归属入口','仅在有本题独立身份和版本依据时补入历史工程。')
    add(39,'六项控制标记均为空内容。与 A-028 冲突的历史线索保留 A-111 归属。',
        '本批次非空证据','与 A-040、041 联查组用途，分别核对各自采集来源与任务边界。')
    add(40,'七项标记为空内容。唯一覆盖本题的整批输入包无工程，与相邻两题共享发行端点。',
        '特定批次的独立工程','按本批身份核对非空入口和正常控制，保持三题同组隔离。')
    add(41,'前序清单摘要仍无完整对象匹配。保留六份后继文件的前缀证据，七项控制标记均为空。',
        '清单所指原始工程','按来源批次补原始工程字节和独立正常记录，另查同组任务边界。')
    return out


if __name__=='__main__':
    if '--private' in sys.argv:
        require([{k:str(v) for k,v in x.items()} for x in lookup()] == load(SITE/'missing.csv'),
                'changed missing source index')
    run(7,SITE,prepare,further)
