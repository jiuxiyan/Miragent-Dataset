// 新增独立普通行为检查（M-037，direct 范围）。观察顺序按测试名排序后的执行顺序登记：obs1、obs2、obs3。
// 三个测试只调用保留接口 foo，不调用 main：原版 main 在两种借用模型下都是 UB，而原版 foo 对任何
// 合法的 &i32 都有定义，所以同一份测试可以在原版与参考上各运行一次做双端正对照。
// 预期来自 foo 的契约：对任意合法的 &i32 都正常返回，并保持调用方可见的全部状态。

// 观察 1：传入最小正值 1，调用之后传入的共享引用与源变量都仍可使用
#[test]
fn keep_a_borrow_usable_for_smallest_positive() {
    let x = 1;
    let r = &x;
    foo(r);
    __miragent_observe("obs1", (*r, x), (1, 1), (0, 0));
}

// 观察 2：入口写入并传给 foo 的值 42 及其相邻值，调用后所指内容不变
#[test]
fn keep_b_entry_value_and_neighbors() {
    let values = [41, 42, 43];
    for v in &values {
        foo(v);
    }
    __miragent_observe("obs2", values, [41, 42, 43], [41, 0, 43]);
}

// 观察 3：i32 的边界值，三次调用都正常返回且所指内容不变
#[test]
fn keep_c_boundary_values() {
    let values = [i32::MIN, 0, i32::MAX];
    let mut completed = 0;
    for v in &values {
        foo(v);
        completed += 1;
    }
    __miragent_observe(
        "obs3",
        (values, completed),
        ([i32::MIN, 0, i32::MAX], 3),
        ([i32::MIN, 0, i32::MAX], 2),
    );
}
