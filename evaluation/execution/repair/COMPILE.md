# 编译差分评测

仅覆盖 A-075、A-078、A-082、A-119。每题必须同时满足指定的编译拒绝、合法行为与私有回归。评分器只处理已有提交与可信评测结果。它不会启动任何被测程序。运行期 FR 另见[运行题计分](SCORING.md)。

## 交付格式

在 evaluation/execution 目录使用独立入口。所有外部路径为绝对路径，输出文件需为新文件。编译题有独立的 schema 和 suite，不能和运行题交换。

```sh
python3 -B repair/compile_score.py suite
python3 -B repair/compile_score.py prepare --submissions "$SUBMISSIONS" --out "$REQUEST"
python3 -B repair/compile_score.py score --submissions "$SUBMISSIONS" --evaluator "$RESULTS" --pin "$EXPECTED_SHA256" --out "$REPORT"
```

输入为包含 schema、suite、run、submissions 的 JSON 对象。前两项取自导出的清单。run 为本次方法和配置的规范摘要。submissions 按 a_id 去重，每项必须有宿主保存的 method_receipt 摘要。已交付的题另含 edits 列表，逐文件提供 source_file、original_code、fixed_code，对应既有可见副本和该文件的最终修改。宿主确认未交付或超时时用 state 取代 edits，分别填 no_patch 或 method_timeout。

## 评测回执

评测目录和外部清单摘要与运行题使用同样的完整性校验。manifest.json 写入 schema、suite、run、request、observations。request 为 prepare 输出的规范摘要。所有内容对象保存在 objects 下，文件名用其 SHA-256。

- 每项观察给出 a_id、task、trial、source、slot、binding 和 measurement。各值与本次请求一致。正常测量的 state 为 observed。client、environment、configuration、lock 分别为受控索引中指定的客户端、平台、配置和原端依赖锁摘要。checks_intact 为 true，after_tree 为不变的候选源码树。
- readset、graph、compiler_out、compiler_err 分别指向被读源文件摘要字典、包解析图、编译器逐行 JSON、标准错误流。code 为编译状态。每一份已交改动均需出现在实际读取的源文件中。原目标只做编译判定，将 normal_exit、stdout、stderr 置为 null。正常检查提交真实退出状态和输出流摘要。编译阶段已失败时不填未产生的正常执行结果。
- 缺测与基础设施失败使用 state 和 report，report 为可核对的故障记录对象摘要。宿主提交的可信清单需与候选分离。方法不能指定评测清单的可信摘要。

只有完整交付时才计算四题的 compile_rate。缺项会得到 null。无法读取文件、表头不符、擅换绑定等情况拒绝导入。校准工具中的维护改动不作为模型提交。

受控交接可使用 `python3 -B repair/handoff.py --release compile --submissions "$SUBMISSIONS" --request "$REQUEST"`。返回的审计摘要不含源码和隐藏测试。更多说明见[运行题协议](SCORING.md)的评测端交接一节。
