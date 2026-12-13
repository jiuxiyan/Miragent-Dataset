# Miragent-Dataset

- [A级数据集全量目录（120条）](Miragent%20A级数据集全量目录（120条）.md)
- [Miragent-A120 统一输入包](Miragent-A120/README.md)：与 A-001 至 A-120 一一对应，包含 120 条 case 的漏洞版本源码归档、解压源码及元数据；其中 51 条含恢复的原始 harness，69 条的原始触发程序未恢复。

输入包提供 [索引](Miragent-A120/index.csv)、[JSONL 清单](Miragent-A120/input_manifest.jsonl)、[覆盖统计](Miragent-A120/package_coverage.json)及[缺失触发程序清单](Miragent-A120/missing_trigger_files.csv)。同一 crate 的独立 case 保留各自编号和目录。

该包是输入材料集合，未包含修复版本或参考补丁，也未重新执行编译、Miri 或 repair。原始 harness 的 Cargo 路径可能需要重定位，私有插桩入口可能依赖原实验源码；具体边界见输入包 README。

下载或克隆后，可校验包内文件：

```sh
cd Miragent-A120
sha256sum -c SHA256SUMS
```

macOS 可使用 `shasum -a 256 -c SHA256SUMS`。
