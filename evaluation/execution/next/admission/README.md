# P5.1 · 审核决定与计分任务

[原计划](../../P5-NEXT.md) · [初次登记结果](initial.json) · [历史版本](../../p5/README.md)

本轮将历史版本的快照检查与新审核决定分开。原版可照旧重建。新入口对实际 120 个私有逐题目录做初次核查，未发现正式决定或待配套的审核文件。当前 120 题继续暂缓。新证据及新场景应在汇总时重新登记。

## 评测端输入

评测端由复核人管理每题目录。[capture.py](capture.py) 只读取该目录及已核验的基线。技术复核建议不作为批准。没有 decision.json 的题自动暂缓。出现未配套的 record.json 时记录为待配套。错误的正式文件会中止生成，修正后重新核对。保留原版本。

- decision.json 的身份字段由 [identity](policy.py) 给出，包含候选版本、题号、两端归档摘要、轨道、隔离组和本题场景表摘要。其余通用字段为 reviewer、signed_off、reason、method_tuning 和 decision。取值分别表示复核人、确认、理由、是否用过方法调优以及决定。决定为 hold、exclude、development、admit、merge 之一。未确认调优用途时标为 unknown。
- 准入和合并还需匹配 [原有评审器](../../../review.py) 核验的 record.json，记录 technical_record_sha256。group_cleared 指本组已审查调优用途。task_id、members、objective_digest 和 required 分别指定计分代表、按编号排序的成员、核准目标摘要和必过场景。所有成员须对合并范围一致确认，跨组或跨轨合并拒收。
- gates 的六个条目与 observations 中每个必过场景的 old、reference 都通过 file 和 sha256 引用私有原件。六项分别为 scope、visibility、comparability、behavior、binding、review。每项必须有相同的身份、gate、reviewer、basis 和 pass。scope 复述必过范围和目标，binding 指明实际工作树、编译读取的树、补丁与回执补丁、依赖图的摘要。
- 每份观察记录包含题号、case_id、端点与发行摘要、版本、场景、判据结论、环境摘要及设施失败标记。工作端另绑定实际源码树、补丁和依赖。环境摘要采用审核通过的可比条件。两端发行版本不同，分别在来源字段核对。每个获准成员必须同时有本轨道主场景、合法行为与私有回归，所有登记的主目标都须在必过范围。若审定范围变化，应另存场景版本再送审。

[policy.py](policy.py) 按独立目标生成计分行，保留合并成员各自的必过场景。[verify.py](verify.py) 在不调用生成器的情况下检查来源、计分归属、组间隔离和清单内容。公开回执使用摘要，私有签署者的身份与其权限须由评测端核实。摘要与布尔确认不提供密码学身份认证，公开重建不能替代原件复核。

## 复核

在数据集根目录执行以下命令。第一条需要原私有目录。第二条使用标准库及公开快照。测试中的 DEMO 编号仅存在于内存，未写入真实审核目录。

```sh
python3 -B evaluation/execution/next/admission/capture.py
python3 -B evaluation/execution/next/admission/test_policy.py
python3 -B evaluation/execution/p5/rebuild.py
```

19 项测试通过。合成样例覆盖两个不同轨道的准入、同组归并、暂缓、排除及开发用途。错误编号、版本、场景、缺签、错绑、重复计分、跨组归并及调优冲突均有拒收验证。真实数据新增准入为零。

## P5.3 交叉核验后的修订

审查中发现，直接调用决策函数时可以混入测试编号，且同组调优范围、技术记录摘要及观察记录与原始判据的对应检查不完整。仅在隔离内存样例中发现；正式目录无审批，历史决定未受影响。现已修正，新增 8 项测试，合计 27 项通过。原版、四试点和扩展队列重新核对一致。

- 演示只接受 demo 命名域和 DEMO 编号，实际入口逐一核对 120 个身份、端点和两套组号。同组成员的用途缺失或未确认时，暂不把该组纳入独立评分。
- 各项证据和观察均须绑定同一份 technical_record_sha256。scope 另含按场景编号索引的 contract_digests。技术记录内的正常用例以 scenario_id 唯一关联，通过 evaluation_receipt_sha256 核对原回执。两端观察的 contract_sha256 与签署范围、技术判据摘要相同，environment 与审核环境摘要相同。具体字段与规范化规则见 [contract_link](capture.py) 和 [obj_hash](policy.py)。
- 同一份私有证据单次读取后即校验摘要。独立检查额外核对摘要格式、唯一性和计分归属。初始登记仅绑定原 50 个场景，新版在汇总阶段对新增场景重新登记。
