// 新增独立普通行为检查（M-124，direct 范围，双端正对照）。观察顺序按测试名排序后的执行顺序登记：obs1、obs2、obs3。
// 三个测试只用指向存活 i32 的合法指针直接调用 myfun / myfun2，不调用 main：原版 main 把返回位置与指针的目标
// 别名、是 UB，而原版 myfun、myfun2 在这些输入上有定义，所以同一份测试可在原版与参考上各跑一遍做正对照。

// 观察 1：经 myfun 的尾调用路径；所指内存已等于返回值 13 时也必须被写成 0。
#[test]
fn keep_delegation_returns_and_writes() {
    let mut slot = 13;
    let returned = myfun(&mut slot);
    __miragent_observe("obs1", (returned, slot), (13, 0), (13, 13));
}

// 观察 2：直接调用 myfun2，初值取 i32 的两个边界值；写入与返回值都与初值无关。
#[test]
fn keep_direct_callee_on_boundary_values() {
    let mut low = i32::MIN;
    let mut high = i32::MAX;
    let from_low = myfun2(&mut low);
    let from_high = myfun2(&mut high);
    __miragent_observe("obs2", (from_low, low, from_high, high), (13, 0, 13, 0), (0, 0, 0, 0));
}

// 观察 3：指针指向数组中间的元素时，写入只落在该元素上，相邻元素不变。
#[test]
fn keep_write_is_confined_to_the_pointee() {
    let mut buffer = [11, 22, 33];
    let returned = myfun(&mut buffer[1]);
    __miragent_observe("obs3", (returned, buffer), (13, [11, 0, 33]), (13, [0, 22, 33]));
}
