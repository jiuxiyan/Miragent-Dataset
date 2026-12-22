// 新增独立检查（direct 范围）。foo 的契约：接受一对合法的共享引用，正常返回，两个被引用的值保持不变。
// 旧测试只用了两个不同局部变量的引用；这里补充"两个引用指向同一位置"（共享引用允许别名）与
// "两个值相等、位置不同"两类输入。原版的 foo 是空函数，这些输入对原版同样有定义，可做双端正对照。
// 两个配置（stacked-borrows、tree-borrows）下预期相同：观察的是 foo 的调用结果，与借用模型无关。

// 观察 1：两个引用指向同一位置时调用完成，被引用的值不变
#[test]
fn keep_accepts_aliasing_pair() {
    let value = 42i32;
    let shared = &value;
    foo((shared, shared));
    __miragent_observe("obs1", (value, *shared), (42, 42), (43, 42));
}

// 观察 2：两个引用指向不同的值、两个值相等时调用完成，两个值都不变
#[test]
fn keep_accepts_equal_values() {
    let (a, b) = (5i32, 5i32);
    foo((&a, &b));
    __miragent_observe("obs2", (a, b), (5, 5), (5, 6));
}
