// 新增独立检查（direct 范围）。三个测试都只用互不重叠的合法输入直接调用 self_copy，
// 不经过 main：原版的 self_copy（custom MIR 里的整块赋值）对这类输入有定义，
// 所以同一份测试在原版端与参考端各跑一遍，作双端正对照。
// 观察顺序按测试名排序后的执行顺序登记：obs1、obs2、obs3。

// 观察 1：同一个数组里相邻但不相交的两半之间复制
#[test]
fn keep_adjacent_halves_of_one_array() {
    let mut data = [1, 2, 3, 4, 5, 6, 7, 8];
    let (left, right) = data.split_at_mut(4);
    self_copy(left.as_mut_ptr() as *mut [i32; 4], right.as_mut_ptr() as *mut [i32; 4]);
    __miragent_observe("obs1", data, [5, 6, 7, 8, 5, 6, 7, 8], [5, 6, 7, 8, 1, 2, 3, 4]);
}

// 观察 2：四个位置全部被源数组覆盖，源数组保持不变
#[test]
fn keep_copy_leaves_source_untouched() {
    let mut source = [i32::MIN, -1, 0, i32::MAX];
    let mut dest = [9, 8, 7, 6];
    self_copy(&mut dest, &mut source);
    __miragent_observe(
        "obs2",
        (dest, source),
        ([i32::MIN, -1, 0, i32::MAX], [i32::MIN, -1, 0, i32::MAX]),
        ([i32::MIN, -1, 0, i32::MAX], [9, 8, 7, 6]),
    );
}

// 观察 3：同一个源数组先后复制到两个不同的目标
#[test]
fn keep_same_source_into_two_destinations() {
    let mut source = [3, 1, 4, 1];
    let mut first = [0; 4];
    let mut second = [0; 4];
    self_copy(&mut first, &mut source);
    self_copy(&mut second, &mut source);
    __miragent_observe(
        "obs3",
        (first, second),
        ([3, 1, 4, 1], [3, 1, 4, 1]),
        ([3, 1, 4, 1], [0, 0, 0, 0]),
    );
}
