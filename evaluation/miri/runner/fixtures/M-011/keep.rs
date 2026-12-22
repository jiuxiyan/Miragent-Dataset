// 新增独立检查（direct 范围）。只经保留接口 retarget 观察“调用之后 *x 指向 target 所指对象、target 不变”。
// 所有输入都在 retarget 的有定义范围内：调用之后只经存入的引用读取，不再经 target 访问所指位置，
// 所以原版与参考都能运行（双端正对照）。观察按测试名排序后的执行顺序登记：obs1–obs3，然后 obs4。

// 观察 1–3：旧目标与 target 的值不同
#[test]
fn keep_retarget_moves_to_target() {
    let old = 123u32;
    let mut alias = &old;
    let mut target = 307u32;
    retarget(&mut alias, &mut target);
    __miragent_observe("obs1", *alias, 307, 123);
    __miragent_observe("obs2", std::ptr::eq(alias, &target), true, false);
    __miragent_observe("obs3", target, 307, 123);
}

// 观察 4：旧目标与 target 的值相同，仍须指向 target
#[test]
fn keep_retarget_retargets_equal_values() {
    let old = 307u32;
    let mut alias = &old;
    let mut target = 307u32;
    retarget(&mut alias, &mut target);
    __miragent_observe("obs4", std::ptr::eq(alias, &target), true, false);
}
