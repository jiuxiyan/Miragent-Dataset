// 新增独立检查（M-325，direct 范围）。保持项直接调用候选自己的 stuff，实参是合法输入：
// x 是由 `&mut` 得到、自它起至少还有 3 个字节的 u8，y 指向另一个独立的、至少 4 字节的数组。
// 原版 stuff 在这些输入上有定义（官方 Tree Borrows 配置下，x 经自身访问其范围之外的位置是允许的），
// 原版与参考端都可以运行（双端正对照）。
// 经 x 读到的值在函数内被丢弃，能从外部观察的只有：调用正常返回、y 的偏移 1 与 3 被写成 42、
// 其余位置（含 x 及其后面的字节）保持不变。
// 观察顺序按测试名排序后的执行顺序登记：obs1、obs2、obs3、obs4、obs5、obs6。

// 观察 1、2：x 与 y 的后备数组都比 4 字节长，偏移 1 与 3 之外的位置不得被写
#[test]
fn keep_a_long_backing_arrays() {
    let mut x = [7u8, 8, 9, 10, 11, 12];
    let mut y = [1u8, 2, 3, 4, 5, 6];
    unsafe { stuff(&mut x[0], y.as_mut_ptr()) };
    __miragent_observe("obs1", x, [7, 8, 9, 10, 11, 12], [7, 8, 9, 42, 11, 12]);
    __miragent_observe("obs2", y, [1, 42, 3, 42, 5, 6], [1, 42, 42, 42, 5, 6]);
}

// 观察 3、4：x 指向更长数组的中间，经 x 读取的偏移 2、3 落在数组末尾；y 恰好 4 字节
#[test]
fn keep_b_x_inside_longer_allocation() {
    let mut buf = [5u8, 6, 7, 8, 9, 10, 11];
    let mut y = [0u8; 4];
    unsafe { stuff(&mut buf[2], y.as_mut_ptr()) };
    __miragent_observe("obs3", buf, [5, 6, 7, 8, 9, 10, 11], [5, 6, 7, 8, 9, 42, 11]);
    __miragent_observe("obs4", y, [0, 42, 0, 42], [0, 42, 0, 0]);
}

// 观察 5、6：同一对数组上连续调用 8 次，每次都正常返回，写入结果稳定
#[test]
fn keep_c_repeated_calls_stable() {
    let mut x = [3u8, 3, 3, 3, 3];
    let mut y = [9u8; 5];
    let mut completed = 0;
    for _ in 0..8 {
        let ok = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| unsafe {
            stuff(&mut x[0], y.as_mut_ptr())
        }))
        .is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs5", completed, 8, 7);
    __miragent_observe("obs6", y, [9, 42, 9, 42, 9], [9, 42, 42, 42, 9]);
}
