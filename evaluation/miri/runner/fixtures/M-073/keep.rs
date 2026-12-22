// 新增独立检查（structural 范围）。程序没有 main 之外的接口，读到的值只在 main 内部使用，
// 外部只能观察修复后的入口能否重复完成。
// 若读取仍落在 Vec 的分配之外或未按 u16 对齐，Miri 报告 Undefined Behavior（memory access failed /
// 所用指针未对齐）；若入口保留了原题末尾的哨兵 panic! 而不正常返回，该测试同样失败。
// 该观察在唯一的配置 default-strict（与官方参数相同，对齐检查开着）下登记。

// 观察 1：入口连续调用 8 次都正常完成
#[test]
fn keep_entry_completes_repeatedly() {
    let mut completed = 0;
    for _ in 0..8 {
        let ok = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| { main(); })).is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs1", completed, 8, 7);
}
