// 新增独立普通行为检查（M-279，direct 范围）。观察顺序按测试名排序后的执行顺序登记：obs1、obs2、obs3。
// 三个测试都只调用保留接口 callee，输入都是指向存活 i32 的有效指针；原版 callee 在这些输入上有定义，
// 因此同一份测试可以在原版与参考两端运行做正对照（原版 main 的非法路径不经过这里）。

// 观察 1：按原 main 的字面量调用后，所指的值不变
#[test]
fn keep_entry_shape_value_unchanged() {
    let mut x = 15;
    callee(&mut x);
    __miragent_observe("obs1", x, 15, 0);
}

// 观察 2：读取数组元素后，被读元素与相邻元素都保持不变
#[test]
fn keep_read_leaves_neighbor_elements_unchanged() {
    let mut data = [3, 4, 5, 6];
    callee(&mut data[1]);
    callee(&mut data[2]);
    __miragent_observe("obs2", data, [3, 4, 5, 6], [3, 0, 0, 6]);
}

// 观察 3：连续多次读取全部正常返回，且所指的值不变
#[test]
fn keep_repeated_reads_complete_without_change() {
    let mut x = 7;
    let mut completed = 0;
    for _ in 0..16 {
        completed += usize::from(
            std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
                callee(&mut x);
            }))
            .is_ok(),
        );
    }
    __miragent_observe("obs3", (completed, x), (16, 7), (16, 0));
}
