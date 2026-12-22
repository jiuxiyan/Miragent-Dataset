// 新增独立检查（M-237，direct 范围）。观察顺序按测试名排序后的执行顺序登记：obs1、obs2。
// 原题可见契约：E 的大小为 4；闭包可以捕获并匹配合法的 V0、V1 值。两项观察都不调用 main（原版的 main 对判别值 2
// 做匹配，是非法路径），只使用候选自己的类型 E，所以原版与参考在合法输入上都有定义，可作双端正对照。
// 不使用 unsafe。

// 观察 1：合法输入域上的行为。闭包捕获指向 E 的共享引用，被调用时匹配到该值所属的变体
#[test]
fn keep_closure_matches_valid_values() {
    let classify = |r: &E| -> u32 {
        let f = || match r {
            E::V0 => 0,
            E::V1 => 1,
            E::V2(_) => 2,
        };
        f()
    };
    __miragent_observe("obs1", (classify(&E::V0), classify(&E::V1)), (0, 1), (1, 0));
}

// 观察 2：类型布局不变量。repr(C) 的 E 以 4 字节判别值为布局：大小 4、对齐 4
#[test]
fn keep_repr_c_layout_unchanged() {
    __miragent_observe(
        "obs2",
        (std::mem::size_of::<E>(), std::mem::align_of::<E>()),
        (4, 4),
        (1, 1),
    );
}
