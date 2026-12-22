// 新增独立检查（direct 范围，M-184）。观察顺序按测试名排序后的执行顺序登记：obs1、obs2、obs3、obs4。
// 三个测试只调用保留接口 deref_meta，传入的都是指向已初始化 *const [i32] 值的指针，
// 即元数据读取有定义的输入。原版的 deref_meta 本身没有缺陷（缺陷只在 main 的部分初始化），
// 所以同一份测试在原版上同样有定义，用作双端正对照。

// 观察 1：整个数组的切片指针
#[test]
fn keep_a_whole_array_length() {
    let data = [7i32, 11, 13, 17, 19];
    let whole: *const [i32] = &data;
    __miragent_observe("obs1", unsafe { deref_meta(&whole) }, 5, 4);
}

// 观察 2、3：从下标 2 开始的子切片，以及末尾的空切片
#[test]
fn keep_b_subslice_and_empty_tail() {
    let data = [1i32, 2, 3, 4, 5, 6];
    let middle: *const [i32] = &data[2..5];
    let tail: *const [i32] = &data[6..];
    __miragent_observe("obs2", unsafe { deref_meta(&middle) }, 3, 6);
    __miragent_observe("obs3", unsafe { deref_meta(&tail) }, 0, 1);
}

// 观察 4：由数据指针与显式长度组成的切片指针，长度 300 超出旧测试覆盖的 0..=5
#[test]
fn keep_c_long_raw_slice_length() {
    let data = [0i32; 300];
    let long: *const [i32] = std::ptr::slice_from_raw_parts(data.as_ptr(), 300);
    __miragent_observe("obs4", unsafe { deref_meta(&long) }, 300, 44);
}
