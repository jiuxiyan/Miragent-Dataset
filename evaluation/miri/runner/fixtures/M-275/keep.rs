// 新增独立检查（direct 范围）。保持项只经保留接口 Bad::do_bad 观察，不调用 main：
// 原题中 do_bad 的默认方法体为空，对任意 i32 接收者都有定义且不改变接收者，
// 所以同一份测试可以在原版与参考上各跑三次做双端正对照。
// 预期由接口契约推出：调用后接收者的值不变。

// 观察 1、2：方法调用写法，接收者取 i32 的两端边界值
#[test]
fn keep_do_bad_preserves_extremes() {
    let mut low = i32::MIN;
    low.do_bad();
    __miragent_observe("obs1", low, i32::MIN, 0);
    let mut high = i32::MAX;
    high.do_bad();
    __miragent_observe("obs2", high, i32::MAX, 1);
}

// 观察 3：完全限定的 trait 路径写法，接收者取超出 i8 范围的值
#[test]
fn keep_do_bad_via_qualified_path() {
    let mut value = 300;
    <i32 as Bad>::do_bad(&mut value);
    __miragent_observe("obs3", value, 300, 44);
}
