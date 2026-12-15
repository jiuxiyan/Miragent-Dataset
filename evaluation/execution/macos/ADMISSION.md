# P5.27 · 从受控材料生成 macOS 评测清单

[首次预检](preflight.json) · [材料检查](intake.py) · [发布与复建](release.py) · [隔离样例](test_release.py) · [原始检查项](../bulk/intake/README.md)

新范围为 `a120-macos-1`。120 份只读身份索引与原件逐字节一致，134 个历史场景和 23 对试点配置均可定位。首次检查的 120 题均缺完整技术包及可信整组用途证明。没有真实交接、批准、冻结或方法实验。样例只使用临时 DEMO 编号，正式入口拒收演示范围。

## 输入与职责

在受控端另设 `Miragent-A120-private/macos/cases/<编号>/`，原始索引不可改写。沿用 [P5.12 字段](../bulk/intake/check.py) 和旧程序的独立复算，运行时使用隔离模块实例和新范围。旧代码和旧版权限文件保持原状。

- 评测维护方提交未签的 `packet.bulk.json`，可用 `scenarios.bulk.json` 追加有原件的场景。每个配置的 environment 绑定 [本机指纹](baseline.json) 的 environment 值为 platform_sha256，target 取主机三元组，toolchain 取环境记录 rustc 的第一行。每端、每项可比证据和真实改动的逐文件校准仍单独验证。目录有历史目标时不能略过。可见材料与非公开输入不重叠。
- 研究负责人提交 `usage.bulk.json` 和可追溯原件。使用状态按成员区分 unused、used 和 unknown。单题 seal 绑定身份、未签材料和本组用途。检查清单可列出当前 seal，不能生成批准。
- 受控交接回执 `handoff.mac.json` 含 scope、a_id、seal、带时区 at、state、basis 和证据引用 evidence。实际交接和已退回分别记 submitted 和 returned。新审核范围需重新交接。未经认证的交接不计数。
- 评测方在证据目录和仓库之外维护独立认证的当前权限清单及其摘要。除既有 usage、decisions、revoked 外，handoffs 按编号登记回执 sha256。审核决定 `decision.bulk.json` 绑定六项依据、现行范围、独立资格和任务身份。整组成员均有当前决定、用途合格且无开发冲突时，同组批准才生效。
- 原件来源、声明真实性、判据语义与独立性由有资格的人员核实。程序只验证约定的证据和权限绑定。可信来源或回执缺失时，不开放正式冻结。若已呈交授权的文件有矛盾，发布检查将中止并保留旧版。

## 核验和版本管理

在 `evaluation/execution` 下运行。初次建独立索引可给 intake 加 `--init`。未给授权源时不产生有效决定。需要授权复核时由评测方提供 `--authority`、`--authority-sha256`。生产所用原件不可置于公开目录。

```sh
python3 -B bulk/intake/test_check.py
python3 -B macos/test_release.py
python3 -B macos/intake.py --id A-119
```

后继程序分别从受控端扫描两次，使用两个空输出目录生成并比对 12 个文件。校验同组处置、两轨任务、去重目标、必过项和撤回。获准未冻列入 approved.csv，scored.csv 仅包含已冻结代表。候选版使用 `--version v1-candidate.5`。真实冻结另需 `--freeze --version v1.0` 和独立授权，复核原始归档后才可进行。后续非空正式版须用 `--previous` 指向前一正式版，复算新增、修订、移出和净增。只有 `--create` 写入新版本目录，禁止覆盖。若所有批准均已撤回，须停用受影响旧版，保留候选状态并记录撤回。

本轮 19 项新测试及 21 项原有预检测试通过，含未签、首次批准、双轨部分批准、同组处置、合并、紧随其后的撤回、材料变化、版本差异及复建不一致。独立程序和人工签认承担不同职责。
