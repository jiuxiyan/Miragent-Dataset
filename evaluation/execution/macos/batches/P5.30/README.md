# P5.30 · 首轮 18 题对账与 20 个当前批次编号

[首轮 18 题](priority.csv) · [本批 20 题](cases.csv) · [主环境 160 项](observations.csv) · [兼容环境 8 项](compatibility.csv) · [补充检查 24 项](supplementary.csv)

M03–M04 的 10 题与 M01–M02 合并，首轮共 18 题均有两类正常观察。程序预检通过两题，均为编译差分。另 16 题仍缺当前范围的运行期目标或单题维护校准。A-067 与 A-118 联查令用途核实范围为 19 个编号。有效用途、真实交接、独立批准和正式冻结均无新增。

本阶段主环境每轮 80 项，两轮共 136 项通过，16 项停止于库编译，8 项遇到解释器不支持的操作。17 题的两类客户端均在两端重复匹配。以下额外观察单列，均不改变主环境判定。

- A-072 的路径依赖构建在两套编译器上均未通过。按注册表依赖加载相同发行字节后，两个正常客户端在两个端点两轮共 8 项通过。保留来源和编译方式差异。
- A-097 的注册表补充构建通过，但两端的后续 Miri 观察均有诊断。该题暂缓，未据此认定哪个版本或上游组件有问题。
- A-022 在 Miri 下遇到不支持的操作。对两份摘要固定、仅使用合法输入的客户端做隔离的本机补充检查，共 8 项通过。没有执行历史目标。补充检查不纳入 Miri 通过统计。

A-029 所列两项历史变更与参考发行版的提交历史分叉，分别见[第一条](https://github.com/capnproto/capnproto-rust/compare/ebf0e4ad4d42e2c32ccd2444732f3398c8e3196b...9c1058bae93a78798563c2df94de1147fbae3c24)和[第二条](https://github.com/capnproto/capnproto-rust/compare/0f6955100c933c6a54f154cf367af29856d86a51...9c1058bae93a78798563c2df94de1147fbae3c24)。A-076 的[登记提交](https://github.com/longshorej/conqueue/compare/1e462c32e7933821ddb26dc49fd4ffa5aeca97b8...cdadc6ade4348ff627a8616ccfda7ef7b04c1650)位于参考版的历史中。这些关系仅用于确定待审范围。

公开核对运行 `python3 -B macos/observations.py --phase P5.30`。评测端增加 `--private` 核查原始记录，再用 `python3 -B macos/priority.py` 核对首轮与补充结果。
