// 新增独立检查（M-327，direct 范围）。保持项直接调用候选自己的 foo，实参是有效的 &mut i32
// （指向存活、已初始化的 i32 的可变引用，合法输入域）。原版 foo 只是经有效的 &mut i32 写入 31，
// 在这些输入上有定义，原版与参考两端都可以运行（双端正对照）。
// 原版 main 没有合法路径（把已失去写权限的引用传给 foo 写入），所以保持项不调用 main；
// 入口是否完成由继承的旧测试 repaired_entry_completes 检查。
// 观察按测试名排序后的执行顺序登记：obs1、obs2、obs3。

// 观察 1：所指位置是数组中间的元素，调用后该元素为 31、相邻元素不变
#[test]
fn keep_a_store_lands_in_callers_storage() {
    let mut data = [3i32, -4, 5];
    foo(&mut data[1]);
    __miragent_observe("obs1", data, [3, 31, 5], [3, 0, 5]);
}

// 观察 2：与原题 main 相同的使用方式——先把派生的引用传给 foo 之前经它写入 18，调用后所有者读到 31
#[test]
fn keep_b_store_overwrites_earlier_write() {
    let x = &mut 42;
    let xref = &mut *x;
    *xref = 18;
    foo(xref);
    __miragent_observe("obs2", *x, 31, 18);
}

// 观察 3：对同一数组的三个元素轮转重复调用（每个元素 8 次），所有元素都为 31
#[test]
fn keep_c_repeated_calls_across_elements() {
    let mut data = [11i32, -22, 33];
    for round in 0..24 {
        let slot = &mut data[round % 3];
        foo(slot);
    }
    __miragent_observe("obs3", data, [31, 31, 31], [31, 31, 33]);
}
