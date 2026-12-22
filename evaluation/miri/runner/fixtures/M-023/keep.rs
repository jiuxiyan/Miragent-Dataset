// 新增独立检查（M-023，direct 范围）。三项观察都只用有效的 i32 指针调用候选自己的 callee，
// 原版 callee 在这些输入上同样有定义，所以原版与参考端都可以运行（双端正对照）。
// 观察顺序按测试名排序后的执行顺序登记：obs1、obs2、obs3。
// 实参写成显式类型的裸指针：保留接口里 xraw 的类型 *mut i32 必须原样保留。

// 观察 1：指针由仍然存活的 &mut 引用派生，写入后经该引用读回
#[test]
fn keep_a_store_is_seen_through_deriving_ref() {
    let mut x = -371i32;
    let xref = &mut x;
    let p: *mut i32 = xref;
    callee(p);
    let through = *xref;
    let direct = x;
    __miragent_observe("obs1", (through, direct), (15i32, 15), (0i32, 0));
}

// 观察 2：指针指向数组中间的元素，只有该元素被写入
#[test]
fn keep_b_store_lands_only_on_target() {
    let mut data = [7i32, -1, 9];
    let p: *mut i32 = &mut data[1];
    callee(p);
    __miragent_observe("obs2", data, [7i32, 15, 9], [7i32, -1, 15]);
}

// 观察 3：两个不同的目标（栈上与堆上）先后各写一次，后一次不影响前一个目标
#[test]
fn keep_c_store_reaches_each_new_target() {
    let mut a = 3i32;
    let mut b = Box::new(4i32);
    let p: *mut i32 = &mut a;
    callee(p);
    let q: *mut i32 = &mut *b;
    callee(q);
    __miragent_observe("obs3", (a, *b), (15i32, 15), (15i32, 4));
}
