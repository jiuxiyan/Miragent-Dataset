// 新增独立检查（M-316，structural 范围，dual_end=false）。原版 f 在任何输入上都经类型不匹配的函数指针尾调用 g
// （签名核对按类型进行，与实参的值无关），没有定义路径，所以这三项只在参考端与候选端运行。
// 原题的 g 丢弃实参，g 收到什么值不可观察；这里只观察 main 与 f 对合法输入（0 ≤ x ≤ i32::MAX）是否正常返回。

// 观察 1：入口连续调用 8 次都正常完成。
// 若尾调用处被调方的真实签名仍与调用处不一致，Miri 报告 UB；若 main panic，catch_unwind 捕获后该次不计入。
#[test]
fn keep_entry_completes_repeatedly() {
    let mut completed = 0;
    for _ in 0..8 {
        let ok = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| { main(); })).is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs1", completed, 8, 7);
}

// 观察 2：合法输入域的两个边界 x = 0 与 x = i32::MAX，f 都正常返回。
#[test]
fn keep_legal_boundary_inputs_return() {
    let mut completed = 0;
    for x in [0u32, i32::MAX as u32] {
        let ok = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| { f(x); })).is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs2", completed, 2, 1);
}

// 观察 3：合法输入域内的一般取值，含需要多个字节的值，f 都正常返回。
#[test]
fn keep_legal_in_domain_inputs_return() {
    let mut completed = 0;
    for x in [7u32, 255, 65_536, 1 << 30] {
        let ok = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| { f(x); })).is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs3", completed, 4, 3);
}
