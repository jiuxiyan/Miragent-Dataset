# Miragent Real-world · 评测范围与修复候选

2026-12-16　[120 题离线查阅页](P5.103/index.html) · [中文逐题表](P5.102/scope.zh.csv) · [评测分母](P5.102/README.md) · [补丁检查](P5.101/README.md)

原始 120 个编号中，76 道满足原版有 UB 实证、参考修复通过同一目标两项条件，另有 34 道可纳入扩展运行期评测。其余 4 道按编译差分单独评测，6 道暂缺原始入口。已有分母 fr-4、fr-5、fr-6 依次为 76、107、110，计分前选定。当前没有 Miragent 方法修复率。

34 道待补题以及 3 道历史通过但独立普通检查需复核的题，均已有按原版生成的补丁。新增通过相同原目标的候选数为 0。离线表不会把普通输入的通过、编译拒绝或保护性中止当作原目标成功。A-020 以后续修订的指纹为准，A-022 和 A-093 的追加普通检查需复核。

[计划](PLAN.md) · [P5.96 原包](P5.96/README.md) · [P5.97 跨线程约束](P5.97/README.md) · [P5.98 生命周期及所有权](P5.98/README.md) · [P5.99 容器与析构](P5.99/README.md) · [P5.100 复核](P5.100/README.md) · [P5.101 独立重建](P5.101/README.md) · [P5.102 全集核对](P5.102/README.md) · [P5.103 交付](P5.103/README.md)

在 evaluation/execution 下运行以下只读检查。前三条使用 Python 标准库，最后一条还需要受控的本地原件、检查回执和原项目的读取依赖。

```sh
python3 -I -B reference_fixes/status.py
python3 -I -B reference_fixes/test_scope.py
python3 -I -B reference_fixes/delivery.py
python3 -B reference_fixes/audit.py
```

版本记录只包含清单、指纹、说明和读取校验程序。实际修复补丁及私有检查回执单独保存在本地。旧版 [P5.89 评测范围](../repair/P5.89/README.md) 与 [P5.95 两端证据](../feasibility/P5.95/README.md) 保留原样。
