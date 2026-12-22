// 新增独立检查（M-024，direct 范围）。三项观察都只用互不别名的合法输入调用候选自己的 foo，
// 原版 foo 在这些输入上同样有定义，所以原版与参考端都可以运行。
// 观察顺序按测试名排序后的执行顺序登记：obs1、obs2、obs3。
// 第二个实参写成显式类型的裸指针：保留接口里 y 的类型 *mut u32 必须原样保留。

// 观察 1：一对独立的局部变量，返回值与两个位置的新值
#[test]
fn keep_a_pair_of_locals() {
    let mut a = 5u32;
    let mut b = 40u32;
    let p: *mut u32 = &mut b;
    let r = foo(&mut a, p);
    __miragent_observe("obs1", (r, a, b), (1u32, 1u32, 2u32), (2u32, 2u32, 1u32));
}

// 观察 2：y 指向数组中间的元素，只有该元素被写入
#[test]
fn keep_b_slot_inside_an_array() {
    let mut a = 0u32;
    let mut data = [7u32, 8, 9];
    let r = foo(&mut a, &mut data[1] as *mut u32);
    __miragent_observe("obs2", (r, data), (1u32, [7u32, 2, 9]), (1u32, [2u32, 8, 9]));
}

// 观察 3：y 指向堆上的位置，写入不依赖目标的原值
#[test]
fn keep_c_heap_target() {
    let mut a = u32::MAX;
    let mut b = Box::new(u32::MAX);
    let r = foo(&mut a, &mut *b as *mut u32);
    __miragent_observe("obs3", (r, a, *b), (1u32, 1u32, 2u32), (1u32, 1u32, u32::MAX));
}
