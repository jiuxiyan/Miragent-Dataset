// 新增独立普通行为检查（M-014）。观察顺序按测试名排序后的执行顺序登记：obs1、obs2、obs3。
// 三个测试只调用 safe，输入都是互不别名的 i32 位置：原版的 safe 与参考逐字相同，
// 在这些输入上有定义，因此原版与参考都可以运行。
// 同一数组里的两个元素用 split_at_mut 分开取，两个引用来自互不重叠的切片。

// 观察 1：相邻的两个 i32 是不同的位置
#[test]
fn keep_adjacent_elements_are_independent() {
    let mut a = [5, 6];
    let (head, tail) = a.split_at_mut(1);
    safe(&mut head[0], &tail[0]);
    __miragent_observe("obs1", a, [1, 6], [5, 6]);
}

// 观察 2：同一数组里不相邻的两个元素
#[test]
fn keep_same_array_elements_are_independent() {
    let mut a = [5, 6, 7];
    let (head, tail) = a.split_at_mut(1);
    safe(&mut head[0], &tail[1]);
    __miragent_observe("obs2", a, [1, 6, 7], [5, 6, 7]);
}

// 观察 3：两个独立局部变量，写入值与未被修改的一方
#[test]
fn keep_separate_locals_write_and_preserve() {
    let mut x = 201;
    let y = -7;
    safe(&mut x, &y);
    __miragent_observe("obs3", (x, y), (1, -7), (202, -7));
}
