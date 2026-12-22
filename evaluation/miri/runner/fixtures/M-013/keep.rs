// 新增独立普通行为检查（M-013，direct 范围）。safe 在互不别名的合法引用上有定义：
// 读取 *x，把 2 赋值给 *y。原版 safe 的函数体在这些输入上同样有定义，
// 所以原版与参考版都能运行这三项观察（双端正对照）。
// 观察按测试名排序后的执行顺序登记：obs1、obs2、obs3。

// 观察 1：同一分配里两个相邻的位置（同一元组的两个字段），写入只落在 y 所指的字段
#[test]
fn keep_a_adjacent_places_in_one_allocation() {
    let mut pair = (11, 22);
    safe(&pair.0, &mut pair.1);
    __miragent_observe("obs1", pair, (11, 2), (2, 22));
}

// 观察 2：写入是覆盖旧值，不是在旧值上累加
#[test]
fn keep_b_write_replaces_old_value() {
    let x = -3;
    let mut y = 7;
    safe(&x, &mut y);
    __miragent_observe("obs2", (x, y), (-3, 2), (-3, 9));
}

// 观察 3：y 的旧值是 i32::MAX 时仍然直接覆盖（累加会溢出）
#[test]
fn keep_c_extreme_old_value() {
    let mut y = i32::MAX;
    safe(&i32::MIN, &mut y);
    __miragent_observe("obs3", y, 2, 2147483647);
}
