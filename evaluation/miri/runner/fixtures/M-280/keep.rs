// 新增独立检查（M-280，direct 范围）。三项观察都用由 &mut 派生的隐藏引用调用候选自己的 callee：
// 写法与 main 相同（mem::transmute_copy 复制引用的位模式，不经重标签）。callee 只读取，
// 所以原版 callee 在这些输入上同样有定义，原版与参考端都可以运行（双端正对照）。
// 旧测试已覆盖由共享引用派生的 HiddenRef；这里换成带可写标签的输入，写入类偏差表现为值的变化，
// 可以由断言检出。
// 观察顺序按测试名排序后的执行顺序登记：obs1、obs2、obs3。

// 观察 1：所指位置的值在调用后保持不变，派生该引用的 &mut 仍可读取
#[test]
fn keep_a_mut_derived_referent_unchanged() {
    let mut x = -371i32;
    let xref1 = &mut x;
    let sneaky: HiddenRef = unsafe { std::mem::transmute_copy(&xref1) };
    callee(sneaky);
    let through = *xref1;
    let direct = x;
    __miragent_observe("obs1", (through, direct), (-371i32, -371), (0i32, 0));
}

// 观察 2：所指位置是数组中间的元素，相邻元素不受影响
#[test]
fn keep_b_neighbouring_elements_untouched() {
    let mut data = [7i32, -1, 9];
    let xref = &mut data[1];
    let sneaky: HiddenRef = unsafe { std::mem::transmute_copy(&xref) };
    callee(sneaky);
    __miragent_observe("obs2", data, [7i32, -1, 9], [7i32, 0, 9]);
}

// 观察 3：堆上的边界值 i32::MIN，连续调用 8 次后仍不变
#[test]
fn keep_c_heap_boundary_referent_unchanged() {
    let mut heap = Box::new(i32::MIN);
    let xref = &mut *heap;
    for _ in 0..8 {
        let sneaky: HiddenRef = unsafe { std::mem::transmute_copy(&xref) };
        callee(sneaky);
    }
    let through = *xref;
    let direct = *heap;
    __miragent_observe("obs3", (through, direct), (i32::MIN, i32::MIN), (0, 0));
}
