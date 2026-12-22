// 新增独立检查（M-044，structural 范围）。原版 foo 对任何输入都是 UB（unknown_code 经共享引用派生的
// 指针写入），这些测试无法在原版上运行，所以没有双端正对照；全部在参考与候选上运行，预期由 foo 的
// 接口契约推出：把 5 写入可变实参所指位置并返回 5，与实参的初值无关。
// 前三个观察只调用保留接口 foo，不调用 main；第四个观察入口可重复完成。
// 观察按测试名排序后的执行顺序登记：obs1、obs2（keep_a），obs3（keep_b），obs4（keep_c）。

// 观察 1、2：foo 返回 5，并把 5 写入实参所指位置（初值 3）
#[test]
fn keep_a_writes_five_and_returns_five() {
    let mut value = 3;
    let got = foo(&mut value);
    __miragent_observe("obs1", got, 5, 3);
    __miragent_observe("obs2", value, 5, 3);
}

// 观察 3：经重借用调用时写入到达所有者本身，返回值仍是 5
#[test]
fn keep_b_write_reaches_owner_through_reborrow() {
    let mut owner = 21;
    let got = {
        let r = &mut owner;
        foo(r)
    };
    __miragent_observe("obs3", (got, owner), (5, 5), (5, 21));
}

// 观察 4：入口连续调用 8 次都正常完成
#[test]
fn keep_c_entry_completes_repeatedly() {
    let mut completed = 0;
    for _ in 0..8 {
        let ok = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| { main(); })).is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs4", completed, 8, 7);
}
