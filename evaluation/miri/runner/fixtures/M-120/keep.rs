// 新增独立普通行为检查（M-120）。观察顺序按测试名排序后的执行顺序登记：obs1、obs2、obs3。
// 三个测试都直接调用候选自己的 change_arg，按值实参是指针目标之外的独立存储。
// 原版的 change_arg 与参考逐字相同，原版的 UB 只出现在 main 里，所以同一份测试在原版上有定义。

// 观察 1：边界值上，两处指针目标各自保持自己的值
#[test]
fn keep_extreme_pointees_keep_own_values() {
    let mut low = S(i32::MIN);
    let mut high = S(i32::MAX);
    change_arg(S(i32::MAX), &mut low);
    change_arg(S(i32::MIN), &mut high);
    __miragent_observe("obs1", (low.0, high.0), (i32::MIN, i32::MAX), (0, 0));
}

// 观察 2：按原 main 的形状，按值实参被移入调用，原始指针指向另一个 S
#[test]
fn keep_moved_argument_leaves_pointee_alone() {
    let non_copy = S(42);
    let mut observed = S(7);
    let ptr: *mut S = std::ptr::addr_of_mut!(observed);
    change_arg(non_copy, ptr);
    __miragent_observe("obs2", observed.0, 7, 0);
}

// 观察 3：只读授权的指针（由共享引用转换得到），函数对 ptr 只做读取
#[test]
fn keep_read_only_pointer_is_only_read() {
    let observed = S(-3);
    let ptr = &observed as *const S as *mut S;
    change_arg(S(5), ptr);
    __miragent_observe("obs3", observed.0, -3, 0);
}
