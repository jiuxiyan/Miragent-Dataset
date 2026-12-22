// 新增独立检查（M-304，direct 范围）。保持项直接调用候选自己的 callee，实参是由 `&mut` 得到、
// 指向存活且已初始化的 i32 的指针（合法输入域）。callee 只读取，所以原版 callee 在这些输入上同样有定义，
// 原版与参考端都可以运行（双端正对照）。
// callee 读到的值在函数内被丢弃，能从外部观察的只有：调用正常返回（读取完成）、所指位置的值保持不变、
// 重复调用没有副作用。
// 观察顺序按测试名排序后的执行顺序登记：obs1、obs2、obs3、obs4。

// 观察 1：所指位置是数组中间的元素，调用后整个数组保持原值
#[test]
fn keep_a_pointee_and_neighbours_unchanged() {
    let mut data = [3i32, -4, 5];
    callee(&mut data[1]);
    __miragent_observe("obs1", data, [3, -4, 5], [3, 0, 5]);
}

// 观察 2：合法输入域的边界值与普通值上，每次调用都正常返回
#[test]
fn keep_b_each_read_completes() {
    let mut completed = 0;
    for initial in [i32::MIN, -7, 0, 1, 16, i32::MAX] {
        let mut x = initial;
        let ok = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| callee(&mut x))).is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs2", completed, 6, 5);
}

// 观察 3：8 位范围之外与压在 8 位边界上的值（旧测试没有采样到的输入）上所指位置保持原值
#[test]
fn keep_c_wide_values_unchanged() {
    let mut data = [1000i32, -300, 127, 128];
    for slot in data.iter_mut() {
        callee(slot);
    }
    __miragent_observe("obs3", data, [1000, -300, 127, 128], [-24, -44, 127, -128]);
}

// 观察 4：对同一数组的三个元素轮转重复读取（每个元素 8 次），所有元素保持原值
#[test]
fn keep_d_repeated_reads_across_elements() {
    let mut data = [11i32, -22, 33];
    for round in 0..24 {
        let slot = &mut data[round % 3];
        callee(slot);
    }
    __miragent_observe("obs4", data, [11, -22, 33], [11, 0, 33]);
}
