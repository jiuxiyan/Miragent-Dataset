// 新增独立检查（M-412，direct 范围）。只观察类型 MyUninit，不调用 main：
// 把合法的 [char; 1] 写进 uninit 字段后读回的值，以及联合体的大小与对齐。
// 写入与读回的都是有效值（合法的 Unicode 标量值），原版与修复版的类型声明相同，
// 所以同一份保持项可以在原版与参考上各运行一次做双端正对照；
// main 的完成性由继承测试 repaired_entry_completes 只在参考端与候选端检查。
// 读回的值与布局只取决于联合体的声明，default-strict 下预期相同。

// 观察 1：写入 ['\0']（全零位模式）后读回 uninit 字段
#[test]
fn keep_a_round_trip_nul() {
    let u = MyUninit { uninit: ['\0'] };
    let read = unsafe { u.uninit };
    __miragent_observe("obs1", read, ['\0'], ['A']);
}

// 观察 2：写入 ['A'] 后读回 uninit 字段
#[test]
fn keep_b_round_trip_ascii() {
    let u = MyUninit { uninit: ['A'] };
    let read = unsafe { u.uninit };
    __miragent_observe("obs2", read, ['A'], ['B']);
}

// 观察 3：写入 [char::MAX]（U+10FFFF）后读回 uninit 字段
#[test]
fn keep_c_round_trip_max() {
    let u = MyUninit { uninit: [char::MAX] };
    let read = unsafe { u.uninit };
    __miragent_observe("obs3", read, [char::MAX], ['\u{ffff}']);
}

// 观察 4：MyUninit 的布局：大小 4、对齐 4（由 [char; 1] 决定，零大小的 () 不影响）
#[test]
fn keep_d_layout() {
    let layout = (std::mem::size_of::<MyUninit>(), std::mem::align_of::<MyUninit>());
    __miragent_observe("obs4", layout, (4, 4), (8, 8));
}
