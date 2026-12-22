// 新增独立检查（structural 范围）。程序没有 main 之外的接口，读到的值只在 main 内部使用，
// 外部只能观察修复后的入口能否重复完成。
// 若读取仍经整数直接转换得到的悬垂指针进行，Miri 报告对悬垂指针的访问（dangling pointer, no provenance）；
// 若入口保留了原题末尾的哨兵 panic! 而不正常返回，该测试同样失败。
// 该观察与是否开启 permissive provenance 无关：permissive 与 default-strict 下预期相同。

// 观察 1：入口连续调用 8 次都正常完成
#[test]
fn keep_entry_completes_repeatedly() {
    let mut completed = 0;
    for _ in 0..8 {
        completed += usize::from(std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| { main(); })).is_ok());
    }
    __miragent_observe("obs1", completed, 8, 7);
}
