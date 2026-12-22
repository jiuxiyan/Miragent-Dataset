// 新增独立普通行为检查（M-027，direct 范围）。只用保留接口 inner 与标准库，不写 unsafe。
// 三个测试的输入里 x 与 _y 指向不同位置，原版 inner 在这些输入上有定义，
// 因此同一份测试可以在原版与参考上各跑做正对照。
// 观察顺序按测试名排序后的执行顺序登记：obs1、obs2、obs3。

// 观察 1：x 与 y 的值相等（位置不同）时仍清零 x，y 不变
#[test]
fn keep_equal_values_still_zeroes_x() {
    let mut x = 3;
    let y = 3;
    let p = &mut x as *mut i32;
    inner(p, &y);
    __miragent_observe("obs1", (x, y), (0, 3), (3, 3));
}

// 观察 2：堆上连续内存的首个元素被清零，相邻元素与 y 不变
#[test]
fn keep_heap_pointee_zeroed_neighbours_kept() {
    let mut v = vec![11, 22];
    let y = 4;
    let p = v.as_mut_ptr();
    inner(p, &y);
    __miragent_observe("obs2", (v[0], v[1], y), (0, 22, 4), (1, 22, 4));
}

// 观察 3：x 与 _y 同属一个数组但位置不同：只清零 x 所指元素，_y 所指元素不变
#[test]
fn keep_same_allocation_disjoint_positions() {
    let mut a = [11, 22];
    let p = a.as_mut_ptr();
    inner(p, &a[1]);
    __miragent_observe("obs3", (a[0], a[1]), (0, 22), (11, 0));
}
