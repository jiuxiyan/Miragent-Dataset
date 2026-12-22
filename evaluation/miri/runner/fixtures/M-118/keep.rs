// 新增独立普通行为检查（M-118，direct 范围）。
// callee 的合法输入：按值实参 S(42)（见证值）与一个指向另一块已初始化、可写存储的 *mut S。
// 三个测试都直接调用候选自己的 callee，只用原版 callee 有定义的输入，可以在原版与参考上双端运行；
// 原版的 UB 只出现在 main 里（指针指向被移动的实参本身），这里不经过 main。
// 观察顺序按测试名排序后的执行顺序登记：obs1、obs2、obs3。

// 观察 1：单个目标被覆盖为 S(0)
#[test]
fn keep_distinct_target_is_overwritten() {
    let mut target = S(7);
    callee(S(42), &mut target);
    __miragent_observe("obs1", target.0, 0, 7);
}

// 观察 2：指针指向数组中间元素时，写入只落在该元素上，相邻元素保持不变
#[test]
fn keep_middle_element_only_is_overwritten() {
    let mut cells = [S(5), S(6), S(7)];
    callee(S(42), &mut cells[1]);
    __miragent_observe("obs2", (cells[0].0, cells[1].0, cells[2].0), (5, 0, 7), (0, 6, 7));
}

// 观察 3：实参不是见证值时，写入仍先落到指针目标（原版在写入之后才断言并 panic）
#[test]
fn keep_non_witness_argument_still_stores() {
    let mut target = S(5);
    let _panicked = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| callee(S(1), &mut target)));
    __miragent_observe("obs3", target.0, 0, 5);
}
