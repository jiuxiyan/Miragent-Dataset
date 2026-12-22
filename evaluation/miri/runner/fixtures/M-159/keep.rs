// 新增独立检查（structural 范围）。核心操作是 main 里的一次 f32 到 i32 的转换调用，结果被丢弃，
// 外部只能观察修复后的入口能否重复完成。若操作数仍在该 intrinsic 的有定义域之外（如原题的 +Inf），
// Miri 在调用处报告 UB；若 main panic，catch_unwind 返回 Err，completed 少计。两种情形该测试都失败。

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
