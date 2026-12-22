// 新增独立检查（structural 范围）。核心操作全部在 main 里完成，写入的局部存储在 main
// 返回后不可见。可独立观察的效果只有两项：入口能否重复完成，以及 crate 根的静态变量 X
// 在入口调用之后是否仍保持它被初始化时的值。
// 两项观察在 official-no-stacked 与 default-strict 两个配置下预期相同。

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

// 观察 2：入口完成后，不可变静态变量仍是它被初始化时的值
#[test]
fn keep_static_keeps_declared_value() {
    main();
    __miragent_observe("obs2", X, 5, 6);
}
