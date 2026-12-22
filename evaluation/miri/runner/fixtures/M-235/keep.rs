// 新增独立检查（structural 范围）。核心操作（闭包对嵌套引用 x 的匹配 `match x { &&_y => {} }`）
// 与它的捕获都写在 main 里，结果被丢弃，外部只能观察修复后的入口能否重复完成。
// 若闭包创建时仍把悬垂的内层引用复制进捕获量，或匹配时经悬垂引用读取，Miri 报告 UB 并中止，
// 该测试无法完成。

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
