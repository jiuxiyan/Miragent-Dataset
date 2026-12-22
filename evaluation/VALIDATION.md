# 公开评测器验收

以下为发布前在 Apple Silicon macOS 上进行的功能核验。所有次数均为运行器测试记录。没有调用模型，也没有把参考修复、提交历史或原始日志放入仓库。

## 克隆后检查

在仓库根目录运行下列命令即可离线核对数据、评分规则、运行清单和输入隔离。仅需 Python 3.9+。实测前再按[安装说明](../README.md#2-准备评测环境)准备编译工具。

```sh
python3 -IB evaluation/miri/dataset.py verify --deep
python3 -IB evaluation/miri/runner/run.py verify
python3 -IB evaluation/realworld/dataset.py verify --deep
python3 -IB evaluation/realworld/runner/run.py verify

W=$(mktemp -d)
W=$(cd "$W" && pwd -P)
python3 -IB evaluation/miri/dataset.py export --out "$W/miri"
python3 -IB evaluation/realworld/dataset.py export --out "$W/realworld"
diff -qr Miragent-Miri/inputs "$W/miri"
diff -qr Miragent-RealWorld/inputs "$W/realworld"
```

预期两条 `diff` 均返回 0，无差异。Miri 导出 837 份文件，Real-world 导出 2,901 份文件。请只将对应题号的导出文件交给方法端。保留评测端的运行器版本、环境摘要和评分回执，以便[独立复算](realworld/runner/README.md#读取与复算)。

## Miri 407

完整参考修复对照覆盖 407 题和 406 个计分组，共执行 5,013 次。455 次官方目标、581 次继承测试、1,737 次行为保持测试、455 次入口观察和 1,785 次独立行为观察全部通过，未决 0 题。

另执行 133 次检查，覆盖 7 份对照提交。两份合法替代实现通过，两份行为改变判为 `behavior_changed`，两份遗漏入口判为 `entry_violation`。一份原始输入判为 `target_rejected`。可以直接按[单题示例](miri/runner/README.md#实测和离线复算)复现最后一项。全量参考修复对照需要评测端另行保管的参考提交，评测新方法时直接使用该方法的提交。

## Real-world 119 · fr-8

[原包校准](realworld/runner/README.md#原包校准)实测全部 251 个语义子项，248 项保持检查通过。A-089 的纠正项判为 `behavior_changed`，L-014、L-015 的纠正项判为 `wrong_result`，符合预期。`calibration.json` 中 `unexpected` 为空。

另用仅增加空格并保留原始换行格式的 119 份合成提交验证补丁还原、编译、测量及复算。251 项均得到判定，116 题语义通过，3 题未满足纠正要求，未决 0 题。该轮只测语义，正式修复率保留为 `null`。

在单独的交接检查中，将 L-038 原包实测的 6 项目标回执与同一请求的新语义结果合并，核对了本地执行与导入回执的判定一致性。其余 450 项外置目标未在本次验收中执行，正式修复率的要求详见[目标测量说明](realworld/runner/targets/)。
