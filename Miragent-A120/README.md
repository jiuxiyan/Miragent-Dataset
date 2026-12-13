# Miragent A120统一输入包 v1

与飞书全量目录A-001至A-120一一对应；只收录已选120条A级，不去重合并同crate的独立case。

## 内容与覆盖
- 120/120条均含实际漏洞版源码归档和解压源码；按原记录校验SHA-256，原记录缺下载URL的条目通过crates.io精确版本查询取回。
- 51/120条含可恢复的原始旧臂harness文件；69条的原始触发程序未恢复，见missing_trigger_files.csv，不用新造PoC填充。
- input_manifest.jsonl和index.csv提供编号、case_id、crate、漏洞版本及包内目录；每条目录有task.json与README.md。
- 源码是漏洞版本；未包含修复版本、参考补丁、新臂运行日志或整理后的根因答案。

## 使用边界
这是可下载的输入材料集合，不是已经验证的120条可直接运行repair任务。harness-original保留原字节，原Cargo路径可能需重定位；私有插桩入口可能依赖原实验源码。可先按case_id检查harness_status与依赖。

本次只收集、恢复、校验与打包，不重新执行编译、Miri、repair，不改变原A级分级与人工复核状态。原文repair_input_included的26/39/55是历史字段；本次源码120条与harness恢复数量是新的打包覆盖口径，不能互相替代。

## 文件校验
SHA256SUMS列出全部成员的SHA-256（不含自身）；解压后可执行sha256sum -c SHA256SUMS。脚本不会自动运行任何crate。
