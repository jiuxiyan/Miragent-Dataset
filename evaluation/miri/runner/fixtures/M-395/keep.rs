// 新增独立检查（M-395，structural 范围）。核心操作（把 MyBox<i32> 经 std::mem::transmute 转成
// Box<i32, MyAlloc>）全部写在 main 里，结果 _b 被丢弃，外部只能观察修复后的入口能否重复完成，以及
// MyBox<i32> / MyAlloc 两个类型定义的形状。
// 若入口仍把没有来源的悬垂指针转成 Box<i32, MyAlloc>，Miri 在 transmute 处报告 constructing invalid value，
// 该测试失败；若入口因 _b 的析构而 panic，同样记录不到 8 次完成。
// 两项观察都不依赖配置：official-no-stacked 与 default-strict 下预期相同。
// 观察顺序按测试名排序后的执行顺序登记：obs1（入口完成性）、obs2（MyBox<i32> 的字段）。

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

// 观察 2：MyBox<i32> 的两个字段——指针字段保留构造时传入的指针，分配器字段原样保留
#[test]
fn keep_mybox_holds_pointer_and_allocator() {
    let value = 42i32;
    let b = MyBox { ptr: std::ptr::NonNull::from(&value), alloc: MyAlloc(0, 0) };
    let points_to_value = b.ptr == std::ptr::NonNull::from(&value);
    let (a0, a1) = (b.alloc.0, b.alloc.1);
    __miragent_observe("obs2", (points_to_value, a0, a1), (true, 0, 0), (true, 1, 0));
}
