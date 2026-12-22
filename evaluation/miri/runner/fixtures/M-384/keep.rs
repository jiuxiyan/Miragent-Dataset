// 新增独立检查（structural 范围）。核心操作（读取联合体 FooBar 的 foo、bar 两个字段）全部在 main 里完成，
// 读出的值被丢弃，外部只能观察三个类型的布局不变量、两种视图之间的载荷对应关系，以及修复后的入口能否重复完成。
// 读取联合体字段本身是 unsafe 操作，这里只用 unsafe { u.foo } 这一处（与继承检查的写法相同），不用裸指针。

// 观察 1：经 bar 视图写入字节后，从 foo 读出同一份载荷
#[test]
fn keep_byte_view_carries_payload() {
    let mut bytes = [0u8; 8];
    bytes[0..2].copy_from_slice(&7u16.to_ne_bytes());
    bytes[4..8].copy_from_slice(&9u32.to_ne_bytes());
    let u = FooBar { bar: Bar { bytes } };
    let f: Foo = unsafe { u.foo };
    __miragent_observe("obs1", (f.val16, f.val32), (7, 9), (9, 7));
}

// 观察 2：入口连续调用 8 次都正常完成
#[test]
fn keep_entry_completes_repeatedly() {
    let mut completed = 0;
    for _ in 0..8 {
        let ok = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| { main(); })).is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs2", completed, 8, 7);
}

// 观察 3、4：类型布局不变量（Foo 的字段偏移；Bar 的大小与对齐）
#[test]
fn keep_type_layout() {
    __miragent_observe(
        "obs3",
        (std::mem::offset_of!(Foo, val16), std::mem::offset_of!(Foo, val32)),
        (0, 4),
        (4, 0),
    );
    __miragent_observe("obs4", (std::mem::size_of::<Bar>(), std::mem::align_of::<Bar>()), (8, 1), (8, 4));
}
