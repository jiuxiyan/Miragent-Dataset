// 新增独立检查（M-333，direct 范围）。保持项直接调用候选自己的 foo，实参是合法输入
//（指向存活、已初始化的 (i32, i32) 的可变引用）。保持项只用原版在官方 Tree Borrows 配置下有定义的两种行为：
// 调用 foo 并丢弃返回的引用后元组不变；经返回的引用读取第二个字段。
// 原版 foo 返回的引用在读取 *xraw 之后已被冻结——经它读取有定义、经它写入是 UB，
// 所以“经返回的引用写入”不进入双端保持项，由继承的旧测试 selects_second_field 与
// writes_through_returned_reference 在候选端检查。原版与参考端都可以运行下面的观察（双端正对照）。
// 观察顺序按测试名排序后的执行顺序登记：obs1、obs2、obs3。

// 观察 1：调用 foo 并丢弃返回的引用后，两个字段都保持不变
#[test]
fn keep_foo_leaves_tuple_unchanged() {
    let mut value = (4, -5);
    let _ = foo(&mut value);
    __miragent_observe("obs1", value, (4, -5), (4, 0));
}

// 观察 2：经返回的引用读到的第二个字段是极值时也原样读出
#[test]
fn keep_reads_extreme_second_field() {
    let mut value = (i32::MIN, i32::MAX);
    let second = foo(&mut value);
    __miragent_observe("obs2", *second, i32::MAX, i32::MIN);
}

// 观察 3：经返回的引用读到第二个字段（负数），而不是第一个字段
#[test]
fn keep_reads_second_field_through_returned_reference() {
    let mut value = (-3, -8);
    let second = foo(&mut value);
    __miragent_observe("obs3", *second, -8, -3);
}
