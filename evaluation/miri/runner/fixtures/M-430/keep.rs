// 新增独立检查（structural 范围）。核心操作（由一个 u32 整数经 std::mem::transmute 重解释出 E 类型的值）
// 全部在 main 里完成，结果只在 main 里被断言后丢弃，外部只能观察修复后的入口能否重复完成，
// 以及候选自己的 E 类型的布局与 V1 的判别值。
// 若入口仍把 1 重解释成 E，Miri 在写入该值时报告
// constructing invalid value at .<enum-tag>: encountered an uninhabited enum variant，该测试失败；
// 若入口 panic 或不返回，同样记录不到 8 次完成。
// 三项观察都不依赖配置：唯一的旧语义配置 default-strict 与官方配置相同。
// 观察顺序按测试名排序后的执行顺序登记：obs1、obs2、obs3。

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

// 观察 2：repr(C) 枚举的布局由声明决定：判别式占 4 字节（与 u32 相同），对齐 4
#[test]
fn keep_enum_layout() {
    let layout = (std::mem::size_of::<E>(), std::mem::align_of::<E>());
    __miragent_observe("obs2", layout, (4, 4), (0, 1));
}

// 观察 3：V1 的判别值为 0。E 就是它的 4 字节判别式，所以可以把 E::V1 的字节按 u32 读出
#[test]
fn keep_v1_discriminant_is_zero() {
    let tag = unsafe { std::mem::transmute::<E, u32>(E::V1) };
    __miragent_observe("obs3", tag, 0, 1);
}
