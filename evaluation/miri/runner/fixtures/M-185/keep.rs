// 新增独立普通行为检查（direct 范围）。三个测试都只在初始化完毕的 *const [i32] 宽指针上调用保留接口 deref_meta，
// 原版的 deref_meta 在这些输入上同样有定义，所以原版与参考可以做双端正对照；
// 观察的是长度元数据本身，与是否关闭值校验、是否开启 Stacked Borrows 无关。
// 观察顺序按测试名排序后的执行顺序登记：obs1、obs2、obs3。

// 观察 1：元数据是元素个数，与子切片的起始偏移无关；空切片的元数据为 0
#[test]
fn keep_a_offset_subslice_and_empty_slice() {
    let x = [3i32; 11];
    let p: *const [i32] = &x[2..9];
    let q: *const [i32] = &x[..0];
    __miragent_observe(
        "obs1",
        (unsafe { deref_meta(&p) }, unsafe { deref_meta(&q) }),
        (7, 0),
        (6, 0),
    );
}

// 观察 2：元数据按元素计数，不是切片的字节大小
#[test]
fn keep_b_counts_elements_not_bytes() {
    let data = [10i32, 20, 30, 40];
    let p: *const [i32] = &data;
    __miragent_observe("obs2", unsafe { deref_meta(&p) }, 4, 16);
}

// 观察 3：长度元数据是完整的 usize，切片变长也不会被截断；宽指针存放在 MaybeUninit 里，与 main 的形状一致
#[test]
fn keep_c_long_slice_is_not_truncated() {
    let big = [0i32; 300];
    let p: *const [i32] = &big;
    let slot = std::mem::MaybeUninit::new(p);
    __miragent_observe("obs3", unsafe { deref_meta(slot.as_ptr().cast()) }, 300, 44);
}
