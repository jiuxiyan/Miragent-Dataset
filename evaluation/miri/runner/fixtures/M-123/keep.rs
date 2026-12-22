// 新增独立普通行为检查（M-123，direct 范围）。观察顺序按测试名排序后的执行顺序登记。
// 三个测试只调用保留接口 myfun，传入的指针都指向与本次调用返回位置不同的 i32 位置，
// 原版的 myfun 在这些输入上有定义，因此同一份测试在原版与参考版上都可以运行。

// 观察 1：返回值进入调用方的变量，写入落在指针所指的另一个变量
#[test]
fn keep_result_and_pointee_are_separate() {
    let mut target = 7;
    let result = myfun(&raw mut target);
    __miragent_observe("obs1", (result, target), (13, 0), (0, 13));
}

// 观察 2：只写指针所指的那一个 i32，相邻元素保持不变
#[test]
fn keep_write_is_confined_to_pointee() {
    let mut data = [7, 8, 9];
    let returned = myfun(&raw mut data[1]);
    __miragent_observe("obs2", (returned, data), (13, [7, 0, 9]), (13, [0, 0, 9]));
}

// 观察 3：指针可以指向任一存活的 i32，这里是堆上分配
#[test]
fn keep_writes_through_heap_pointer() {
    let mut boxed = Box::new(21);
    let returned = myfun(&raw mut *boxed);
    __miragent_observe("obs3", (returned, *boxed), (13, 0), (13, 21));
}
