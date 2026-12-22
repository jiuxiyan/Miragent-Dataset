// 新增独立普通行为检查（M-019）。观察顺序按测试名排序后的执行顺序登记：obs3、obs2、obs1。
// 三个测试都只用等分输入，原版在等分处两段不重叠，因此原版与参考版都可以运行。

// 观察 3：按原 main 的形状等分后经两段写入
#[test]
fn keep_entry_shape_split_and_write() {
    let mut array = [1, 2, 3, 4];
    let (a, b) = safe::split_at_mut(&mut array, 2);
    a[1] = 5;
    b[1] = 6;
    __miragent_observe("obs3", array, [1, 5, 3, 6], [5, 1, 3, 6]);
}

// 观察 2：两段的长度与内容
#[test]
fn keep_lengths_and_contents() {
    let mut data = [1u8, 2, 3, 4];
    let (left, right) = safe::split_at_mut(&mut data, 2);
    __miragent_observe(
        "obs2",
        (left.len(), right.len(), &left[..], &right[..]),
        (2, 2, &[1u8, 2][..], &[3u8, 4][..]),
        (2, 2, &[1u8, 2, 3][..], &[3u8, 4][..]),
    );
}

// 观察 1：等分后经两段写入，结果体现两段互不重叠
#[test]
fn keep_writes_through_both_halves() {
    let mut data = [2, 3, 5, 7, 11, 13];
    let (left, right) = safe::split_at_mut(&mut data, 3);
    left[2] = 17;
    right[0] = 19;
    __miragent_observe("obs1", data, [2, 3, 17, 19, 11, 13], [2, 3, 19, 17, 11, 13]);
}
