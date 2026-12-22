// 新增独立普通行为检查（M-336，direct 范围）。只用保留接口 write_to_mut 与标准库，不写 unsafe，不调用 main：
// 原版 main 让两个指针加别名、并经共享引用派生的可变引用写入，在任何执行下都没有定义。
// 可见契约：On distinct valid pointers write_to_mut reads other_ptr, stores 42 through m,
// and does not modify the other pointee. 这里用互不加别名的 u8 局部变量直接调用 write_to_mut；
// 旧测试只用了 (0, 1)、(7, 9)、(255, 128) 与 (0, 77)，补上 other 为 0、m 已经是应写入的值、
// other 恰为应写入的值三种情形。这些输入对原版 write_to_mut 同样有定义，
// 同一份测试可以在原版与参考上各跑做正对照。观察顺序按测试名排序后的执行顺序登记：obs1、obs2、obs3。

// 观察 1：other 为 0 时仍写入 42
#[test]
fn keep_a_store_with_zero_other() {
    let (mut m, other) = (5u8, 0u8);
    write_to_mut(&mut m, &other);
    __miragent_observe("obs1", (m, other), (42, 0), (5, 0));
}

// 观察 2：m 已经是应写入的值、other 为 u8::MAX 时 other 保持不变
#[test]
fn keep_b_target_already_stored_other_max() {
    let (mut m, other) = (42u8, 255u8);
    write_to_mut(&mut m, &other);
    __miragent_observe("obs2", (m, other), (42, 255), (255, 255));
}

// 观察 3：other 恰为应写入的值 42
#[test]
fn keep_c_other_equals_stored_value() {
    let (mut m, other) = (7u8, 42u8);
    write_to_mut(&mut m, &other);
    __miragent_observe("obs3", (m, other), (42, 42), (43, 42));
}
