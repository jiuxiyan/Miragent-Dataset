// 新增独立普通行为检查（M-413，direct 范围）：只调用保留接口 cast，传入的指针全部指向有效的 E。
// cast 没有返回值：能观察到的只有“调用正常完成”与“所指的枚举值保持不变”。
// 原版 cast 在这些输入上有定义，所以同一份测试在原版与参考上各运行一遍作正对照。
// 观察顺序按测试名排序后的执行顺序登记：obs1、obs2、obs3。

// 观察 1：三个成员各调用一次后，判别值保持不变
#[test]
fn keep_cast_leaves_each_variant_unchanged() {
    let values = [E::A, E::B, E::C];
    for value in &values {
        cast(value);
    }
    __miragent_observe(
        "obs1",
        [values[0] as u32, values[1] as u32, values[2] as u32],
        [0, 1, 2],
        [1, 1, 1],
    );
}

// 观察 2：堆上单个 E（Box 分配的 1 字节对象）与数组内部元素的指针
#[test]
fn keep_cast_leaves_heap_and_interior_values_unchanged() {
    let boxed = Box::new(E::C);
    cast(&*boxed);
    let values = [E::B, E::A, E::B];
    for index in 0..values.len() {
        cast(values.as_ptr().wrapping_add(index));
    }
    __miragent_observe(
        "obs2",
        ([values[0] as u32, values[1] as u32, values[2] as u32], *boxed as u32),
        ([1, 0, 1], 2),
        ([1, 1, 1], 1),
    );
}

// 观察 3：每个成员连续调用 8 次后状态不变
#[test]
fn keep_cast_repeats_without_effect() {
    let values = [E::C, E::A, E::B];
    for _ in 0..8 {
        for index in 0..values.len() {
            cast(&values[index]);
        }
    }
    __miragent_observe("obs3", values.map(|value| value as u32), [2, 0, 1], [2, 0, 2]);
}
