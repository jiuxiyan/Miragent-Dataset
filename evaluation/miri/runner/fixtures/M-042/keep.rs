// 新增独立检查。原版 foo 在任何输入上都把已被写入失效的共享引用作为返回值返回
// （返回值重标签时 UB），所以观察只在参考端登记：入口完成性，以及返回的引用确实
// 别名到实参自己的字段 1、经它读到的值未被改动。
// 若候选仍返回已失效的引用（或有其他非法访问），Miri 报告 Undefined Behavior
// 并中止进程，该测试失败；若入口 panic，该次调用不计入。
// 两个配置（Stacked Borrows 与 Tree-Borrows）下预期相同。

// 观察 1：入口连续调用 8 次都正常完成
#[test]
fn keep_a_entry_completes_repeatedly() {
    let mut completed = 0;
    for _ in 0..8 {
        let ok = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| { main(); })).is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs1", completed, 8, 7);
}

// 观察 2：返回的引用与实参的字段 1 是同一位置；观察 3：经返回的引用读到的值
#[test]
fn keep_b_returned_reference_aliases_field() {
    let mut value = (4, 5);
    let field = &value.1 as *const i32;
    let ret = foo(&mut value);
    let same = std::ptr::eq(ret.unwrap(), field);
    __miragent_observe("obs2", same, true, false);
    let through = *ret.unwrap();
    __miragent_observe("obs3", through, 5, 4);
}
