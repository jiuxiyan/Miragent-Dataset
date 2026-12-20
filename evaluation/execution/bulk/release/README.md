# Miragent Real-world Dataset · v1-candidate.4

2026-12-15 · [进度与逐阶段记录](../../PROGRESS.md) · [原计划](../../P5-BULK.md) · [机器汇总](../v1-candidate.4/summary.json) · [逐题结论](../v1-candidate.4/held.csv) · [与第三版的差异](../v1-candidate.4/changes.csv)

**30 个编号新增 51 个有原件可查的历史目标。正式获准和冻结均为 0，距首轮目标还差 30 个独立任务。** 两轨仍处于候选阶段，未启动 P6。正式分母与修复率均为 `null`。本轮没有执行新的故障目标、模型修复或正式方法实验。

| 项目 | [第三版](../../admission/release/README.md) | 第四版 |
|---|---:|---:|
| 原编号 / 隔离组 | 120 / 109 | 120 / 109 |
| 登记场景 / 涉及编号 | 83 / 26 | 134 / 46 |
| 运行期目标场景 / 编译差分目标场景 | 10 / 7 | 61 / 7 |
| 有目标记录的编号 | 10 | 40 |
| 同时有目标记录、匹配公开对照和匹配私有回归 | 8 | 18 |
| 可送审 / 已交接 / 已签认 / 已冻结 | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 |

余下 66 个场景含 38 个公开正常对照、23 个私有回归、1 个配置探针和 4 个补充项。场景数包含不同角色，同一编号可以有多条记录。新增 51 项的参考端观察中，43 项正常、6 项编译拒绝、1 项诊断阶段未决、1 项定义内中止。不同阶段和配置分别保留，不能据此计算任务通过率。

| 轨道 | 编号 | 待复核 | 阻塞 | 获准 | 可冻结 | 冻结 | 获准未冻结 | 修复率 |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| 运行期 | 116 | 67 | 49 | 0 | 0 | 0 | 0 | 未计算 |
| 编译差分 | 4 | 3 | 1 | 0 | 0 | 0 | 0 | 未计算 |

## P5.11–P5.24 执行结果

| 阶段 | 结果与边界 |
|---|---|
| [P5.11](../history/README.md) | 核 120 题用途、109 组成员。主攻 40 组联查 44 题，30 题有可归属的审计对象。缺覆盖相关时期的组用途确认，109 组仍为未知 |
| [P5.12](../intake/README.md) | 分开未签预检和真实授权。21 项测试覆盖两轨、非零批准、合并、撤回及错绑等情况。生产目录未见完整技术包或签认 |
| [P5.13](../pilot/README.md) | 复核 12 对正常观察，11 项校准测试通过。[补齐 50 条准确索引](../deps/README.md)，147 个准确发行包仍缺，7 个视图的原锁查询停在包字节缺失 |
| [P5.14](../pilot/q1-1/README.md) | A-119 和 A-062 分别核对基线及两个主目标。历史 Linux 与本机 macOS 证据分列，缺同环境完整记录，均未送审 |
| [P5.15](../pilot/q1-2/README.md) | 四试点核 23 条拟必过配置、9 个单列场景。另核[四题六个历史目标](../pilot/q1-3/README.md)，找出三份有上游变更字段关联的线索 |
| [P5.16](../q2/README.md) | 12 题核 368 条归档记录。10 题补认 28 个目标。A-073、117 双端缺原锁 |
| [P5.17](../q3a/README.md) | 单视图 10 题核 94 条观察，各补认 1 项历史目标 |
| [P5.18](../q3b/README.md) | 后 10 题核 214 条观察，补认 13 项历史目标。[主攻池中期表](../main-pool.csv)逐项列明缺件 |
| [P5.19](../q4/README.md) | 8 题复核 642 条功能索引。排除与入口重叠的内容后有 16 个不同对象，仍需审核行为和独立性 |
| [P5.20](../q5/README.md) | 14 题的 10 份已绑定控制指针都与入口集合重叠。A-031、071、108 各有 1 份仅标记功能对照的材料，待定归属 |
| [P5.21](../q6/README.md) | 8 题中有 5 题、7 个旧视图找到额外参考清单线索，四个编译编号单独列示 |
| [P5.22](../q7/README.md) | 50 题中 7 题、13 个旧视图有额外参考清单线索。A-024 的历史预期发生变化，保留争议。6 题仍缺原入口，实际解阻 0 |
| [P5.23](../reconcile/README.md) | 逐题复算身份、分组、配置和未获准集合。主攻池覆盖全部 7 类、22/48 个来源批次。没有真实交接、退回或获准记录 |
| P5.24 | 两次空目录各复建 20 份文件，逐字节一致。受控端重建 120 份索引通过。发布第四候选版，正式冻结暂缓 |

## 当前最接近送审的范围

[18 个编号](../main-pool.json)已有三类记录。即使 18 题全部获准且没有合并，达到 30 个任务仍要补齐至少 12 个其他编号。实际审批量取决于证据质量及独立决定。主攻池内还有 20 个已补认目标的 Q3 编号需要正常行为和独立回归，另有两题缺双端原锁。技术材料齐备但只等用途核实的编号数为 0。没有独立审核吞吐样本，不能估计批准日期。

1. **研究与方法负责人**按[组表](../groups.csv)和[逐题历史](../history/evidence.csv)核实提示、检索、选模、调优用途及例外，先核 A-119、062，再核主攻 40 组。缺日志不作为未使用证明。
2. **评测维护**优先核两试点的最终可见文件、诊断与检索边界，补同配置的三类材料及实际读取依据。A-075、029、076 各有一份上游变更线索，先核来源、任务边界和改动前后读取的树。发行升级校准不足以确认单题改动。
3. **独立复核人**确认权限和独立性，逐题审核行为、例外、可接受结果及必要配置。只有技术材料和用途证据齐备后才交接。对 A-024、036、074、089 的分歧保留相反观察，缺原件或未决时继续暂缓。

## 清单和校验

- [候选任务](../v1-candidate.4/tasks.csv)、[场景](../v1-candidate.4/scenarios.csv)、[配置](../v1-candidate.4/configurations.csv)、[六项依据](../v1-candidate.4/gates.csv)、[决定索引](../v1-candidate.4/decisions.csv)。任务表保留原始定位字段，第四版补证见变更表和六项依据。以 execution 为证据路径根，井号后为行键。23 条拟审配置均未获准。
- [可计分](../v1-candidate.4/scored.csv)、[合并](../v1-candidate.4/merged.csv)、[开发](../v1-candidate.4/development.csv)、[排除](../v1-candidate.4/excluded.csv)均为空表。唯一当前去向是[未签暂缓](../v1-candidate.4/held.csv)，不能解读为独立人员签署了 120 条暂缓决定。
- [逐批两轨](../v1-candidate.4/batches.csv)、[偏差](../v1-candidate.4/bias.json)、[来源与版本摘要](source.json)、[独立回执](../v1-candidate.4/independent.json)、[两次复建](rebuild-receipt.json)、[受控端原件核验](../private_check/README.md)。

在数据集根目录执行。Python 3.9、3.10 需已有 tomli。前四条仅用公开材料，最后两条需受控环境。复建使用两个空目录，各带入 108 份固定输入，分别生成 5 份对账产物和 15 份候选文件，未带入已发布结果。受控端另核 19 卷、431 份原件、76,356 个归档成员和 8,762 个对象，逐字节核对重新生成的 120 份索引，并检查候选任务身份。以上均为材料校验，未重跑归档程序。

```sh
python3 -B evaluation/execution/bulk/release/test_release.py
python3 -B evaluation/execution/bulk/release/build.py
python3 -B evaluation/execution/bulk/independent/verify.py --release evaluation/execution/bulk/v1-candidate.4 --report evaluation/execution/bulk/reconcile/rescan.json
python3 -B evaluation/execution/bulk/release/rebuild.py
python3 -B evaluation/execution/bulk/release/build.py --private
python3 -B evaluation/execution/bulk/private_check/verify_private.py --release evaluation/execution/bulk/v1-candidate.4
```
