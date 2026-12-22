// 新增独立检查（direct 范围）。safe 只在两个参数不互为别名时有定义，这里一律传入互不别名的实参；
// 原版的 safe 在这种输入上同样有定义，所以同一份测试可以在原版与参考上双端对照。
// 预期由接口契约推出：调用后 x 所指的值保持不变，y 所指的 Cell 被写成 1。
// 观察顺序按测试名排序后的执行顺序登记：obs1、obs2、obs3。

// 观察 1：Cell 的初值与 x 的值不同
#[test]
fn keep_cell_set_and_x_preserved() {
    let x = -3;
    let mut y = std::cell::Cell::new(4);
    safe(&x, &mut y);
    __miragent_observe("obs1", (x, y.get()), (-3, 1), (-3, 4));
}

// 观察 2：同一个 Cell 在两次调用之间被改写后再次调用
#[test]
fn keep_repeated_call_sets_cell_again() {
    let x = 0;
    let mut y = std::cell::Cell::new(i32::MIN);
    safe(&x, &mut y);
    y.set(5);
    safe(&x, &mut y);
    __miragent_observe("obs2", (x, y.get()), (0, 1), (0, 5));
}

// 观察 3：x 是静态变量，且 Cell 的初值与 x 的值相同
#[test]
fn keep_static_target_with_equal_initial_value() {
    static X: i32 = 6;
    let mut y = std::cell::Cell::new(X);
    safe(&X, &mut y);
    __miragent_observe("obs3", (X, y.get()), (6, 1), (6, 6));
}
