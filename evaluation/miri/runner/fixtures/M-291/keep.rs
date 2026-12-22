// 新增独立普通行为检查（M-291）。三个测试都只调用保留接口 inner，传入的裸指针与 &mut 引用指向不同的存活对象：
// 原版的 inner 在这类输入上有定义，所以原版与参考版可以运行同一份测试。
// 观察顺序按测试名排序后的执行顺序登记：obs1、obs2、obs3。

// 观察 1：inner 只读取，不改写 x 所指的存储，也不改写 _y 所指的存储（三个值对，含 i32::MIN）
#[test]
fn keep_a_leaves_both_values_untouched() {
    let mut x = 3;
    let mut y = -4;
    inner(&mut x, &mut y);
    let first = (x, y);
    let mut x = i32::MIN;
    let mut y = 1;
    inner(&mut x, &mut y);
    let second = (x, y);
    let mut x = 127;
    let mut y = -128;
    inner(&mut x, &mut y);
    let third = (x, y);
    __miragent_observe(
        "obs1",
        (first, second, third),
        ((3, -4), (i32::MIN, 1), (127, -128)),
        ((-4, -4), (1, 1), (-128, -128)),
    );
}

// 观察 2：x 指向数组中段的元素、_y 指向另一个变量：inner 返回后两处都保持原值
#[test]
fn keep_b_array_element_is_untouched() {
    let mut buf = [10, 20, 30];
    let mut y = 40;
    let (_, tail) = buf.split_at_mut(1);
    inner(tail.as_mut_ptr(), &mut y);
    __miragent_observe("obs2", (buf, y), ([10, 20, 30], 40), ([10, 0, 30], 40));
}

// 观察 3：x 与 _y 指向不同的变量但值相等：仍是合法输入，inner 正常返回且不改写
#[test]
fn keep_c_equal_values_at_distinct_locations() {
    let mut x = 5;
    let mut y = 5;
    inner(&mut x, &mut y);
    __miragent_observe("obs3", (x, y), (5, 5), (5, 0));
}
