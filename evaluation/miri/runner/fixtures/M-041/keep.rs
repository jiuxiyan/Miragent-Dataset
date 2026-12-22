// 新增独立检查（M-041，structural 范围）。原版 foo 不论输入如何都返回已被写入失效的共享引用，
// 没有合法输入，所以保持项只在参考端运行。main 没有输出、返回值被丢弃，外部只能观察入口能否
// 重复完成；保留接口 foo(x: &mut (i32, i32)) -> &i32 的功能契约（返回指向字段 1 的共享引用、
// 两个分量都不改变）经直接调用 foo 观察。
// 观察按测试名排序后的执行顺序登记：keep_a、keep_b、keep_c。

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

// 观察 2：返回的引用读到输入的字段 1（输入 (5, -3)，与旧测试的四组输入都不同）
#[test]
fn keep_b_reads_field_one_of_input() {
    let mut value = (5, -3);
    let r = foo(&mut value);
    __miragent_observe("obs2", *r, -3, 5);
}

// 观察 3：返回的引用与元组的字段 1 是同一位置
// 观察 4：调用后元组的两个分量都保持原值
#[test]
fn keep_c_aliases_field_and_preserves_tuple() {
    let mut value = (5, -3);
    let field = std::ptr::addr_of!(value.1);
    let r = foo(&mut value);
    __miragent_observe("obs3", std::ptr::eq(r, field), true, false);
    __miragent_observe("obs4", value, (5, -3), (42, -3));
}
