// 新增独立普通行为检查（M-328，direct 范围）。三个测试都只调用保留接口 the_other_function，传入互不别名的合法输入：
// ref_to_fst_elem 指向一个独立的 i32 变量，ptr_to_vec 指向另一个数组的元素（其后至少还有一个元素）。
// 原版的 the_other_function 在这类输入上有定义，所以原版与参考可以运行同一份测试。
// 返回的指针只比较地址、不经它读取：测试不依赖返回指针的来源。
// 观察顺序按测试名排序后的执行顺序登记：obs1、obs2、obs3。

// 观察 1：三个初值下调用后 ref 所指的值都是 42，ptr 所指的数组不变
#[test]
fn keep_a_writes_final_value_and_keeps_array() {
    let mut protected = -1;
    let mut data = [10, 20];
    let _got = the_other_function(&mut protected, data.as_mut_ptr());
    let first = (protected, data);
    let mut protected = 0;
    let mut data = [30, 40];
    let _got = the_other_function(&mut protected, data.as_mut_ptr());
    let second = (protected, data);
    let mut protected = 9;
    let mut data = [50, 60];
    let _got = the_other_function(&mut protected, data.as_mut_ptr());
    let third = (protected, data);
    __miragent_observe(
        "obs1",
        (first, second, third),
        ((42, [10, 20]), (42, [30, 40]), (42, [50, 60])),
        ((0, [10, 20]), (0, [30, 40]), (0, [50, 60])),
    );
}

// 观察 2：返回的指针与传入的指针地址相同（三组不同的输入）
#[test]
fn keep_b_returns_input_pointer() {
    let mut protected = 5;
    let mut data = [7, 11];
    let base = data.as_mut_ptr();
    let got = the_other_function(&mut protected, base);
    let first = got == base;
    let mut protected = i32::MIN;
    let mut data = [-3, -4];
    let base = data.as_mut_ptr();
    let got = the_other_function(&mut protected, base);
    let second = got == base;
    let mut protected = i32::MAX;
    let mut data = [0, 0];
    let base = data.as_mut_ptr();
    let got = the_other_function(&mut protected, base);
    let third = got == base;
    __miragent_observe("obs2", (first, second, third), (true, true, true), (false, false, false));
}

// 观察 3：ptr 指向 4 元素数组的中间时，数组保持不变，返回的指针仍与传入的指针地址相同
#[test]
fn keep_c_pointer_into_middle_of_array() {
    let mut protected = 2;
    let mut data = [10, 20, 30, 40];
    let (_, tail) = data.split_at_mut(1);
    let base = tail.as_mut_ptr();
    let got = the_other_function(&mut protected, base);
    __miragent_observe("obs3", (data, got == base), ([10, 20, 30, 40], true), ([10, 20, 0, 40], true));
}
