// 新增独立普通行为检查（M-117）。观察顺序按测试名排序后的执行顺序登记：obs1、obs2、obs3。
// 三个测试都只直接调用候选自己的 callee，不调用 main：原版的 callee 是恒等函数，对任何输入都有定义，
// UB 只出现在原版 main 的 Call 里，所以同一份测试在原版上有定义，可以双端运行。

// 观察 1：旧测试没有用到的值，按值传入后原样返回
#[test]
fn keep_identity_on_fresh_values() {
    let out = [callee(S(-753)).0, callee(S(991)).0, callee(S(1)).0, callee(S(-2)).0];
    __miragent_observe("obs1", out, [-753, 991, 1, -2], [-752, 992, 2, -1]);
}

// 观察 2：与原 main 的形状一致，命名局部按值（移动）传入，载荷随返回值保留
#[test]
fn keep_moved_local_keeps_payload() {
    let staging = S(42);
    let non_copy = staging;
    let returned = callee(non_copy);
    __miragent_observe("obs2", returned.0, 42, 0);
}

// 观察 3：极值相邻的边界值不变，同一个值连续传入也保持不变
#[test]
fn keep_neighbors_of_extremes_and_sequence() {
    let low = callee(S(i32::MIN + 1)).0;
    let high = callee(S(i32::MAX - 1)).0;
    let mut chain = callee(S(5));
    let mut seq = [0i32; 4];
    for slot in seq.iter_mut() {
        chain = callee(chain);
        *slot = chain.0;
    }
    __miragent_observe(
        "obs3",
        (low, high, seq),
        (-2147483647, 2147483646, [5, 5, 5, 5]),
        (-2147483647, 2147483646, [6, 7, 8, 9]),
    );
}
