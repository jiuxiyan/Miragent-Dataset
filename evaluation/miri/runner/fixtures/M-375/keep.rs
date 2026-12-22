// 新增独立普通行为检查（M-375，direct 范围）。
// 观察按测试名排序后的执行顺序登记：
// keep_identity_and_value_of_i32 → keep_interior_pointer_targets_that_element →
// keep_successive_results_are_independent → keep_wide_type_value_and_identity →
// keep_x_field_lives_in_packed_foo。
// 前五项的输入都是指向活对象、按类型对齐的裸指针。原版的 raw_to_ref 在这些输入上有定义
// （函数体就是一次指针到引用的 transmute），因此同一份测试在原版与参考版上各跑一遍做正对照。
// 只观察值类型：(值, 地址是否相同) 这样的元组，不打印引用本身。
// 最后一项按候选自己的类型定义读取 Foo 的布局量，守住 main 非法路径的来源：packed 布局。

// 观察 1：返回引用的解引用值与地址
#[test]
fn keep_identity_and_value_of_i32() {
    let x = -7i32;
    let r = unsafe { raw_to_ref(&x) };
    __miragent_observe("obs1", (*r, std::ptr::eq(r, &x)), (-7, true), (-7, false));
}

// 观察 2、3：指向数组中间元素与末尾元素的指针
#[test]
fn keep_interior_pointer_targets_that_element() {
    let data = [10, 20, 30, 40];
    let middle = unsafe { raw_to_ref(data.as_ptr().add(1)) };
    __miragent_observe("obs2", (*middle, std::ptr::eq(middle, &data[1])), (20, true), (30, true));
    let last = unsafe { raw_to_ref(data.as_ptr().add(3)) };
    __miragent_observe("obs3", (*last, std::ptr::eq(last, &data[3])), (40, true), (30, true));
}

// 观察 4：两次调用得到的引用各自指向各自的对象，互不影响
#[test]
fn keep_successive_results_are_independent() {
    let (first, second) = (1i32, 2i32);
    let a = unsafe { raw_to_ref(&first) };
    let b = unsafe { raw_to_ref(&second) };
    __miragent_observe("obs4", (*a, *b), (1, 2), (2, 2));
}

// 观察 5：宽度超过 32 位的类型上的值与地址
#[test]
fn keep_wide_type_value_and_identity() {
    let x = 4294967297u64;
    let r = unsafe { raw_to_ref(&x) };
    __miragent_observe("obs5", (*r, std::ptr::eq(r, &x)), (4294967297, true), (4294967297, false));
}

// 观察 6：类型布局不变量。Foo 保持 #[repr(packed)]：对齐为 1，x、y 两个 i32 字段之间没有填充，大小为 8。
// 测试名排在最后，使 obs6 是最后一个执行的观察。
#[test]
fn keep_x_field_lives_in_packed_foo() {
    __miragent_observe("obs6", (std::mem::align_of::<Foo>(), std::mem::size_of::<Foo>()), (1, 8), (4, 8));
}
