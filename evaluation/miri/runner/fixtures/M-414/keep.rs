// 新增独立检查（structural 范围）。核心操作（由 i32 的位模式经 std::mem::transmute 重解释出 Foo 的值，
// 再用 mem::discriminant 读取它的判别值）全部在 main 里完成，结果 _val 被丢弃，
// 外部只能观察修复后的入口能否重复完成，以及候选自己的 Foo 类型四个成员的判别值。
// 若入口仍把 42 重解释成 Foo 并读取判别值，Miri 在 official-checks-disabled 下报告
// enum value has invalid tag、在 default-strict 下报告 constructing invalid value，该测试失败；
// 若入口 panic 或不返回，同样记录不到 8 次完成。
// 两项观察都不依赖配置：official-checks-disabled 与 default-strict 下预期相同。
// 观察顺序按测试名排序后的执行顺序登记：obs1、obs2。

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

// 观察 2：Foo 的四个成员保持原题声明的判别值（repr(C) 枚举未写出判别值时从 0 起依次编号）
#[test]
fn keep_variants_keep_their_discriminants() {
    let tags = [Foo::A as i32, Foo::B as i32, Foo::C as i32, Foo::D as i32];
    __miragent_observe("obs2", tags, [0, 1, 2, 3], [1, 2, 3, 4]);
}
