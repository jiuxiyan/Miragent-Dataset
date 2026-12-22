// 新增独立普通行为检查（direct 范围）。
// 核心操作 SetDiscriminant(*ptr, 1) 在合法域（*ptr 已是某个 Some）上是空操作：
// 这里观察调用后变体与负载是否原样保留。全部输入都是非零负载，原版在这些输入上
// 同样有定义，所以同一份测试在原版与参考上各运行一次做双端正对照。
// 这些测试不调用 main：原版的 main 把 None 传给 set_discriminant，是 UB 路径。
// 观察顺序按测试名排序后的执行顺序登记：obs1、obs2、obs3。

// 观察 1：边界负载（最小值、-1、1、最大值）设置判别值后变体与负载都不变
#[test]
fn keep_boundary_payloads_are_kept() {
    let mut seen = [(false, 0); 4];
    let values = [i32::MIN, -1, 1, i32::MAX];
    for (slot, value) in seen.iter_mut().zip(values) {
        let mut item = Option::Some(std::num::NonZero::new(value).unwrap());
        set_discriminant(&mut item);
        *slot = match item {
            Option::Some(got) => (true, got.get()),
            Option::None => (false, 0),
        };
    }
    __miragent_observe(
        "obs1",
        seen,
        [(true, i32::MIN), (true, -1), (true, 1), (true, i32::MAX)],
        [(false, 0), (false, 0), (false, 0), (false, 0)],
    );
}

// 观察 2：连续调用两次、重新赋值后再调用，读回的负载都等于写入的值
#[test]
fn keep_repeated_calls_leave_state_unchanged() {
    let mut item = Option::Some(std::num::NonZero::new(7).unwrap());
    set_discriminant(&mut item);
    set_discriminant(&mut item);
    let after_two = match item {
        Option::Some(got) => got.get(),
        Option::None => 0,
    };
    item = Option::Some(std::num::NonZero::new(5).unwrap());
    set_discriminant(&mut item);
    let after_reassign = match item {
        Option::Some(got) => got.get(),
        Option::None => 0,
    };
    __miragent_observe("obs2", (after_two, after_reassign), (7, 5), (1, 1));
}

// 观察 3：从 None 出发，每次重新赋值为新的 Some 后调用，读回的负载等于写入值
#[test]
fn keep_set_after_each_reassignment() {
    let mut item = Option::None;
    let mut read_back = [0; 3];
    for (step, value) in [2, -3, 11].into_iter().enumerate() {
        item = Option::Some(std::num::NonZero::new(value).unwrap());
        set_discriminant(&mut item);
        read_back[step] = match item {
            Option::Some(got) => got.get(),
            Option::None => 0,
        };
    }
    __miragent_observe("obs3", read_back, [2, -3, 11], [3, -2, 12]);
}
