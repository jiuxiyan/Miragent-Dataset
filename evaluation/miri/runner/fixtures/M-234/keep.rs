// 新增独立检查（structural 范围）。原题与修复后的程序只向标准输出打印，
// 没有可从测试里读取的返回值或状态；这里只观察修复后的入口能否重复完成。
// 若 main 仍对无居民的枚举读取判别值、解引用空指针，或在中途 panic，
// Miri 的诊断与 panic 都会使该测试失败。预期值由“入口应正常完成”推出，与标准输出的内容无关。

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
