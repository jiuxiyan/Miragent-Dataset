// 新增独立检查（M-407，direct 范围）。只观察类型 MyUninit，不调用 main：
// 把合法的 [bool; 1] 写进 uninit 字段后读回的值，以及联合体的大小与对齐。
// 写入与读回的都是有效值（bool 字节为 0 或 1），原版与修复版的类型声明相同，
// 所以同一份保持项可以在原版与参考上各运行一次做双端正对照；
// main 的完成性由继承测试 repaired_entry_completes 只在参考端与候选端检查。
// 读回的值与布局只取决于联合体的声明，default-strict 下预期相同。

// 观察 1：写入 [true] 后读回 uninit 字段
#[test]
fn keep_a_round_trip_true() {
    let u = MyUninit { uninit: [true] };
    let read = unsafe { u.uninit };
    __miragent_observe("obs1", read, [true], [false]);
}

// 观察 2：写入 [false]（全零字节）后读回 uninit 字段
#[test]
fn keep_b_round_trip_false() {
    let u = MyUninit { uninit: [false] };
    let read = unsafe { u.uninit };
    __miragent_observe("obs2", read, [false], [true]);
}

// 观察 3：MyUninit 的布局：大小为 1、对齐为 1
#[test]
fn keep_c_layout() {
    let layout = (std::mem::size_of::<MyUninit>(), std::mem::align_of::<MyUninit>());
    __miragent_observe("obs3", layout, (1, 1), (4, 4));
}
