# Miragent-Dataset

- [A级数据集全量目录（120条）](Miragent%20A级数据集全量目录（120条）.md)
- [Miragent-A120 统一输入包](Miragent-A120/README.md)：与 A-001 至 A-120 一一对应，包含 120 条 case 的漏洞版本源码归档、解压源码及元数据；其中 51 条含恢复的原始 harness，69 条的原始触发程序未恢复。
- [Miragent 历史材料恢复包](Miragent-Recovered-All-Materials/README.txt)：包含 19 个独立 ZIP 分卷、完整文件级恢复清单、审计报告、逐 Case/逐分卷覆盖和来源记录。

输入包提供 [索引](Miragent-A120/index.csv)、[JSONL 清单](Miragent-A120/input_manifest.jsonl)、[覆盖统计](Miragent-A120/package_coverage.json)及[缺失触发程序清单](Miragent-A120/missing_trigger_files.csv)。同一 crate 的独立 case 保留各自编号和目录。

该包是输入材料集合，未包含修复版本或参考补丁，也未重新执行编译、Miri 或 repair。原始 harness 的 Cargo 路径可能需要重定位，私有插桩入口可能依赖原实验源码；具体边界见输入包 README。

历史材料恢复包约 7.3 GB，大文件使用 Git LFS 存储。克隆前需安装 Git LFS；分卷大小和 SHA-256 见 [`MATERIAL-VOLUME-SHA256.json`](Miragent-Recovered-All-Materials/MATERIAL-VOLUME-SHA256.json)。恢复材料仅表示历史原件已整理，不表示 Benchmark 已完全可复现；本次未重新运行实验、测试或自动修复。
