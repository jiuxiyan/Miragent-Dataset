// 新增独立检查（structural 范围）。main 没有输出，
// 可独立观察的效果有两项：入口能否重复完成，以及 crate 根的不可变静态变量 X 在入口
// 调用之后是否仍是它被声明时的值。
// 若 main 仍把指向不可变 static 的共享引用改写成可变引用，Miri 在转换处报告
// writing to alloc1 which is read-only，该次调用不会正常完成，观察 1 失败。
// default-strict 与官方目标是同一解释器配置，两项观察的预期相同。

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

// 观察 2：入口完成后，不可变静态变量仍是它被声明时的值
#[test]
fn keep_static_keeps_declared_value() {
    main();
    __miragent_observe("obs2", X, 5, 6);
}
