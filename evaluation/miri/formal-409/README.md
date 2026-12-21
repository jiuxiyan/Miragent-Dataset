# Miri 409 题评测入口

当前 [v2 进度](../review-409/PROGRESS.md) · [评分协议](PROTOCOL.zh.md) · [新版任务](../review-409/tasks.jsonl) · [必检项](../review-409/requirements.csv) · [整改计划](../remediation-409/README.md)

本目录的 Python 代码服务于 v2。这里与代码并列的历史数据表、进度和 HTML 保留旧协议下的验收结果，用于核对继承关系。旧版 409 个 accepted 不能作为新版功能结论。复现旧协议时使用 [c7b1a7a 的完整检出](https://github.com/jiuxiyan/Miragent-Dataset/tree/c7b1a7a348efc7179a5ef7d71c1a260403c2d89c/evaluation/miri/formal-409)。

v2 当前表位于 [review-409](../review-409/)。在仓库根目录运行以下命令，使用 Python 3.9 或更高版本。公开核验和评分都不执行 Rust。方法端只能读取导出目录。

~~~sh
python3 -I -B evaluation/miri/dataset_409.py summary
python3 -I -B evaluation/miri/dataset_409.py verify --deep
python3 -I -B evaluation/miri/dataset_409.py export --out ../miri-inputs
~~~

正式评分先核对新版准入。未获得新版证据的已提交题目保持未决。校准使用专用标识，只用于复验评分规则和对照，不能据此计算论文修复率。
