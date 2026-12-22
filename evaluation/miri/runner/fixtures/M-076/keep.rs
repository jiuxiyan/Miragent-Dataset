// 新增独立普通行为检查（M-076，direct 范围）。三个测试只用存活的 i32 存储调用 make_ref：
// 这是核心操作有定义的输入，原版的 make_ref 本身正确，所以原版与参考版都能运行（双端正对照）。
// 三个测试都不调用 main：原版 main 里的读取是 UB。
// 观察顺序按测试名排序后的执行顺序登记：
// keep_array_element_identity、keep_read_back_after_write、keep_reads_track_storage。
// 预期与是否开启有效性检查、Stacked Borrows 无关，official-weakened 与 default-strict 下相同。

// 观察 1：指向数组中间元素的指针：引用落在同一地址，读出该元素，写入只改该元素
#[test]
fn keep_array_element_identity() {
    let mut data = [10, 20, 30];
    let p = &mut data[1] as *mut i32;
    let r = unsafe { make_ref(p) };
    let same_address = r as *mut i32 == p;
    let before = *r;
    *r = 22;
    __miragent_observe("obs1", (same_address, before, data), (true, 20, [10, 22, 30]), (true, 20, [22, 20, 30]));
}

// 观察 2：经引用写入后，同一引用与原变量读到的都是新值
#[test]
fn keep_read_back_after_write() {
    let mut x = 7;
    let p = &mut x as *mut i32;
    let r = unsafe { make_ref(p) };
    *r = 40;
    let read_back = *r;
    __miragent_observe("obs2", (read_back, x), (40, 40), (40, 7));
}

// 观察 3：旧测试取值表之外的一组取值，经引用读出的都是存储的当前值
#[test]
fn keep_reads_track_storage() {
    let mut seen = [0i32; 4];
    for (slot, initial) in seen.iter_mut().zip([i32::MIN + 1, -8, 8, i32::MAX - 1]) {
        let mut x = initial;
        let r = unsafe { make_ref(&mut x) };
        *slot = *r;
    }
    __miragent_observe("obs3", seen, [-2147483647, -8, 8, 2147483646], [-8, -2147483647, 8, 2147483646]);
}
