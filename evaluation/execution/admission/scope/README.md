# P5.6 · 四个试点的范围与缺件

[24 条场景索引](scenarios.csv) · [24 项待核问题](review.csv) · [环境与方法用途](provenance/README.md) · [来源版本](baseline.json)

**四题均保留未签认状态。** 每个场景都有现有证据位置、源文件摘要、按字段规范化的场景行摘要和拟定用途。先处理两个单编号组 A-119 与 A-062，另两题并行补证。表内拟必过项须经独立人员确认。

| 审查草案 | 主目标 | 公开对照 | 私有回归 | 其他记录 | 待判断事项 |
|---|---:|---:|---:|---:|---|
| [A-119](drafts/A-119.md) | 1 | 1 | 1 | 0 | 不启用默认特性的基线与另启特性的接受分开 |
| [A-062](drafts/A-062.md) | 2 | 1 | 1 | 3 | 区分配置探针与正常对照，核查文档和输入边界 |
| [A-075](drafts/A-075.md) | 2 | 1 | 1 | 0 | 原环境的依赖归属、两个场景与单一目标的关系 |
| [A-074](drafts/A-074.md) | 2 | 1 | 1 | 6 | 书面裁定两端均异常的派生项，区分拒绝阶段 |
| 合计 | 7 | 4 | 4 | 9 | 共 15 项拟必过，另 9 项保留原始观察 |

## 缺件分工

- 技术核查可继续处理真实发行变更、实际构建工作树、客户端回执和可见视图。保留每次测试的角色和配置。
- 需要原环境佐证的内容包括同版本同配置的主目标记录、历史进程实际使用的依赖与源码。现有 [87 行环境矩阵](provenance/matrix.csv) 覆盖 137 次既有观察，其中 50 次属于 7 个主目标。Linux 与 macOS 的记录独立列示。
- 需要独立复核人确认的内容包括必过范围、争议项处理、私有回归是否提供独立观察、可见输入及模型检索边界、方法调优用途和最终决定。四组的调优用途都未确定。评测器校准本身不证明方法调优，旧记录中的个别未运行声明也不足以签署全组未调优。

从仓库根目录运行以下只读检查。草案引用相对路径，场景表的 evidence 从 evaluation/execution 解析，review.csv 继承第二候选版的索引并从 evaluation/execution/next 解析。

```sh
python3 -B evaluation/execution/admission/scope/prepare.py
python3 -B evaluation/execution/admission/scope/test_prepare.py
python3 -B evaluation/execution/admission/scope/provenance/audit.py
python3 -B evaluation/execution/admission/scope/provenance/test_audit.py
```
