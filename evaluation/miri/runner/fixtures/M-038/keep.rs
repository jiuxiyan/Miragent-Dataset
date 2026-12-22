// 新增独立普通行为检查（M-038，direct 范围）。
// 四项观察都只调用 foo、只用合法输入（None，或 Some 包着指向存活、已初始化 i32 的共享引用）：
// 原版 foo 的函数体为空，在这类输入上有定义，所以同一份测试可以在原版与参考上各跑一次做正对照。
// 原版 main 总是先把已失效的共享引用传给 foo，这里不调用 main。
// 观察顺序按测试名排序后的执行顺序登记：obs1、obs2、obs3、obs4。

// 观察 1：None 被接受，调用正常返回
#[test]
fn keep_a_none_is_accepted() {
    let accepted = std::panic::catch_unwind(|| foo(None)).is_ok();
    __miragent_observe("obs1", accepted, true, false);
}

// 观察 2、3：Some 所指的对象在调用后保持不变，传参用的共享引用在调用后仍可读取
#[test]
fn keep_b_some_referent_unchanged() {
    let value = -73;
    let shared = &value;
    foo(Some(shared));
    __miragent_observe("obs2", value, -73, 0);
    __miragent_observe("obs3", *shared, -73, 0);
}

// 观察 4：所指对象是数组元素时，调用后整个数组保持不变
#[test]
fn keep_c_referent_inside_array() {
    let data = [5, -73, 9];
    foo(Some(&data[1]));
    foo(None);
    __miragent_observe("obs4", data, [5, -73, 9], [5, 0, 9]);
}
