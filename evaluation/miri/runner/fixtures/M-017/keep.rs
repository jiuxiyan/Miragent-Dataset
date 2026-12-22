// 新增独立检查（direct 范围）。只经保留接口 test 观察三件事：调用把 5 写入 x 所指的堆对象且分配仍然存活，
// 返回值是经 y 读到的 i32，y 所指位置不变。所有输入都在 test 的有定义范围内（x 是真实堆对象、y 指向
// 另一个存活的 i32），原版的 test 与参考逐字相同，所以同一份检查在两端都有定义；不调用 main。
// test 遗忘自己的 Box：这里用 Box::from_raw 收回所有权并释放。先释放、后登记观察，使观察处的断言失败时
// 不会留下泄漏。观察按测试名排序后的执行顺序登记：obs1，然后 obs2–obs4，最后 obs5。

// 观察 1：同一块分配连续两次调用（第二次调用时堆对象已经是 5），每次都返回各自的 y
#[test]
fn keep_box_reused_for_second_call() {
    let (first_y, second_y) = (17, 23);
    let raw = Box::into_raw(Box::new(0));
    let first = unsafe { test(Box::from_raw(raw), &first_y) };
    let second = unsafe { test(Box::from_raw(raw), &second_y) };
    drop(unsafe { Box::from_raw(raw) });
    __miragent_observe("obs1", (first, second), (17, 23), (17, 5));
}

// 观察 2–4：x 与 y 不别名；y 的裸指针与原题 main 一样由 &mut 局部变量转换得到
#[test]
fn keep_distinct_box_and_y() {
    let mut y = 17;
    let ptr = &mut y as *const i32;
    let raw = Box::into_raw(Box::new(0));
    let got = unsafe { test(Box::from_raw(raw), ptr) };
    let stored = unsafe { *raw };
    drop(unsafe { Box::from_raw(raw) });
    __miragent_observe("obs2", got, 17, 5);
    __miragent_observe("obs3", stored, 5, 0);
    __miragent_observe("obs4", y, 17, 5);
}

// 观察 5：边界值——y 为 i32::MAX 与 -1，堆对象初值分别为负数与正数
#[test]
fn keep_extreme_y_values() {
    let (max, minus_one) = (i32::MAX, -1);
    let first_raw = Box::into_raw(Box::new(-7));
    let got_max = unsafe { test(Box::from_raw(first_raw), &max) };
    let second_raw = Box::into_raw(Box::new(3));
    let got_minus_one = unsafe { test(Box::from_raw(second_raw), &minus_one) };
    drop(unsafe { Box::from_raw(first_raw) });
    drop(unsafe { Box::from_raw(second_raw) });
    __miragent_observe("obs5", (got_max, got_minus_one), (2147483647, -1), (2147483647, 0));
}
