# Miragent-Dataset

## 评测准备进度

[父清单核对与原件追溯](evaluation/PARENT.md) · [120 条原版与验证端点校验表](evaluation/data/endpoints.csv)

[完善计划](evaluation/PLAN.md) · [核验报告与使用方法](evaluation/README.md) · [120 条逐项进度](evaluation/data/readiness.csv) · [69 条原件追溯](evaluation/data/recovery.csv)

基于下方原始包生成了 41 条隔离工作副本，完成 56 个工程的路径检查。9 条合法控制经本机 Miri 验证。尚未执行目标负例和参考端验证，当前没有冻结为正式计分任务的样本。评审数据可能包含修复线索，不能整体提供给模型。

## 原始材料

- [A级数据集全量目录（120条）](Miragent%20A级数据集全量目录（120条）.md)
- [Miragent-A120 统一输入包](Miragent-A120/README.md)：与 A-001 至 A-120 一一对应，包含 120 条 case 的漏洞版本源码归档、解压源码及元数据；其中 51 条含恢复的原始 harness，69 条的原始触发程序未恢复。

输入包提供 [索引](Miragent-A120/index.csv)、[JSONL 清单](Miragent-A120/input_manifest.jsonl)、[覆盖统计](Miragent-A120/package_coverage.json)及[缺失触发程序清单](Miragent-A120/missing_trigger_files.csv)。同一 crate 的独立 case 保留各自编号和目录。

该包是输入材料集合，未包含修复版本或参考补丁，也未重新执行编译、Miri 或 repair。原始 harness 的 Cargo 路径可能需要重定位，私有插桩入口可能依赖原实验源码；具体边界见输入包 README。
