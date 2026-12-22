// 新增独立普通行为检查（M-122）。观察顺序按测试名排序后的执行顺序登记：obs1、obs2、obs3。
// 三个测试都直接调用候选自己的 myfun，指针由已初始化的 i32 变量取得，与被调方的返回位置无关。
// 原版的 myfun 与参考逐字相同，原版的 UB 只出现在 main 里，所以同一份测试在原版上有定义。

// 观察 1：返回值是与指针目标无关的常量 13
#[test]
fn keep_constant_return_across_pointees() {
    let mut first = -256;
    let mut second = 100;
    let mut third = 1000;
    let results = (myfun(&mut first), myfun(&mut second), myfun(&mut third));
    __miragent_observe("obs1", results, (13, 13, 13), (-256, 100, 1000));
}

// 观察 2：只读授权的指针（由共享引用转换得到），函数对 ptr 只做读取
#[test]
fn keep_pointer_from_shared_reference_only_read() {
    let value = -13;
    let ptr = &value as *const i32 as *mut i32;
    let result = myfun(ptr);
    __miragent_observe("obs2", (result, value), (13, -13), (13, 0));
}

// 观察 3：个位数的指针目标，返回 13 且目标保持不变
#[test]
fn keep_single_digit_pointee_unchanged() {
    let mut value = 5;
    let result = myfun(&mut value);
    __miragent_observe("obs3", (result, value), (13, 5), (5, 5));
}
