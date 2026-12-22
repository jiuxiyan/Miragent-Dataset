// 新增独立检查（direct 范围）。只调用保留接口 callee，不调用 main：原版 main 把同一个局部
// 移入两个按值参数，没有有定义的路径；原版 callee 与参考逐字相同，在相互独立的实参上有定义，
// 所以同一份测试可以在原版与参考上各跑一遍做正对照。
// callee 的全部可观察行为只有两种：witness 为 42 时返回，witness 不是 42 时 assert_eq! 使它 panic。
// 对 y 的写入不可观察（y 按值传入、没有返回值、S 没有 Drop）。
// 两项观察都不含引用或指针，与借用模型无关：stacked-weakened 与 tree-weakened 下预期相同。

// 观察 1：witness 为 42 时，对一组取值各异的 y 都正常返回
#[test]
fn keep_accepts_witness_42_across_values() {
    let mut completed = 0;
    for y in [i32::MIN, -7, -1, 0, 1, 41, 42, 43, i32::MAX] {
        let ok = std::panic::catch_unwind(|| callee(S(42), S(y))).is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs1", completed, 9, 8);
}

// 观察 2：witness 不是 42 时，callee 的断言使它 panic
#[test]
fn keep_rejects_other_witnesses() {
    let rejected = |witness: i32| {
        std::panic::catch_unwind(|| callee(S(witness), S(0))).is_err()
    };
    __miragent_observe(
        "obs2",
        (rejected(41), rejected(43), rejected(-1)),
        (true, true, true),
        (false, false, false),
    );
}
