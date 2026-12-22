// 新增独立普通行为检查（M-323，direct 范围）。只用保留接口 Bad::do_bad 与标准库，不写 unsafe，不调用 main。
// do_bad 的默认实现是空方法：对任何 &mut i32 调用后接收者的值不变并正常返回。
// 旧测试只用 -1、0、42 与 7 这几个小数值；这里补上 i32 两端的边界值与另外两种调用写法
// （完全限定路径、经 dyn Bad 调用）。这些输入对原版同样有定义（原版的 do_bad 与参考相同），
// 同一份测试可以在原版与参考上各跑做正对照。观察顺序按测试名排序后的执行顺序登记：obs1、obs2、obs3。

// 观察 1：下边界 i32::MIN 经完全限定路径调用后保持不变
#[test]
fn keep_a_lower_boundary_preserved() {
    let mut low = i32::MIN;
    <i32 as Bad>::do_bad(&mut low);
    __miragent_observe("obs1", low, i32::MIN, 0);
}

// 观察 2：上边界 i32::MAX 经方法调用写法保持不变
#[test]
fn keep_b_upper_boundary_preserved() {
    let mut high = i32::MAX;
    high.do_bad();
    __miragent_observe("obs2", high, i32::MAX, 0);
}

// 观察 3：经 trait 对象 dyn Bad 调用后值保持不变
#[test]
fn keep_c_dyn_dispatch_preserves_value() {
    let mut value = -12345;
    let receiver: &mut dyn Bad = &mut value;
    receiver.do_bad();
    __miragent_observe("obs3", value, -12345, -12344);
}
