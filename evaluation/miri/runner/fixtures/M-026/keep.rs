// 新增独立普通行为检查（M-026，direct 范围）。
// 三项观察都只用 x 与 y 不指向同一位置的输入：原版 inner 在这类输入上、在 Stacked Borrows 与 Tree Borrows
// 两种借用模型下都有定义，所以同一份测试可以在原版与参考上各跑一次做正对照。
// 观察顺序按测试名排序后的执行顺序登记：obs1、obs2、obs3。

// 观察 1：按修复后入口的形状——共享引用借用自独立副本，原始指针由 &mut x 转换得到
#[test]
fn keep_copy_borrowed_as_shared_reference() {
    let mut x = 3;
    let copy = x;
    let xraw = &mut x as *mut i32;
    let xref = &copy;
    inner(xraw, xref);
    __miragent_observe("obs1", (x, copy), (0, 3), (3, 3));
}

// 观察 2：x 与 y 是不同位置但值相等
#[test]
fn keep_equal_values_at_distinct_locations() {
    let (mut x, y) = (5, 5);
    inner(&mut x, &y);
    __miragent_observe("obs2", (x, y), (0, 5), (5, 5));
}

// 观察 3：写入只落在 x 所指的那一个元素
#[test]
fn keep_store_confined_to_pointed_element() {
    let mut data = [1, 2, 3];
    inner(&mut data[1] as *mut i32, &data[2]);
    __miragent_observe("obs3", data, [1, 0, 3], [1, 2, 0]);
}
