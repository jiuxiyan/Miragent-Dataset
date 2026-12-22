// 新增独立检查（M-269，structural 范围）。观察顺序按测试名排序后的执行顺序登记：
// keep_entry_completes_repeatedly → keep_invariants_of_packed_layout → keep_pointer_field_targets_g。
// main 读出的值被丢弃，外部只能观察入口完成性；另外两项按候选自己的类型定义观察 Data 的布局量
// 与指针字段所指的静态变量。只用标准库和保留的类型、静态变量与 main，不写 unsafe。

// 观察 1：入口连续调用 8 次都正常完成
#[test]
fn keep_entry_completes_repeatedly() {
    let mut completed = 0;
    for _ in 0..8 {
        let ok = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| { main(); })).is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs1", completed, 8, 7);
}

// 观察 2：类型布局不变量。Data 保持 #[repr(C, packed)]：对齐为 1，pad 在偏移 0，ptr 紧随其后（偏移 1），
// 字段之间与之后都没有填充（大小恰为 1 + 引用的大小）。
#[test]
fn keep_invariants_of_packed_layout() {
    __miragent_observe(
        "obs2",
        (
            std::mem::align_of::<Data>(),
            std::mem::offset_of!(Data, pad),
            std::mem::offset_of!(Data, ptr),
            std::mem::size_of::<Data>() == 1 + std::mem::size_of::<&'static i32>(),
        ),
        (1, 0, 1, true),
        (8, 8, 0, false),
    );
}

// 观察 3：指针字段所指的静态变量。ptr 字段存的是 &G，G 的值为 0；读 packed 字段用普通的字段访问。
#[test]
fn keep_pointer_field_targets_g() {
    let w = Wrapper { align: 0, data: Data { pad: 0, ptr: &G } };
    let p = w.data.ptr;
    __miragent_observe("obs3", (*p, std::ptr::eq(p, &G)), (0, true), (0, false));
}
