// 新增独立普通行为检查（M-064，direct 范围）。三个测试只调用 direct_raw 与 via_ref，不调用 main
// （原版 main 把 ptr::without_provenance(0x10) 传给 via_ref，建立引用是 UB）。
// 输入只用原版也有定义的两类：指向存活元组（数组元素、堆上分配）的指针，以及只交给 direct_raw 的
// 没有来源的指针（原版的 direct_raw 只取地址）。接口返回裸指针，读取要写 unsafe，所以这里只比较地址；
// 经返回指针读出值的检查来自继承的旧测试。
// 观察顺序按测试名排序后的执行顺序登记：
// keep_array_element_field_zero、keep_heap_tuple_field_zero、keep_no_provenance_address_only。
// 三项观察都不访问内存，与采用 Stacked Borrows 还是 Tree Borrows 无关，两个配置下相同。

// 观察 1：指向数组元素的指针：两个函数都返回该元素字段 0 的地址
#[test]
fn keep_array_element_field_zero() {
    let data = [(7, 8), (9, 10)];
    let base = &data[1] as *const (i32, i32);
    let expected = std::ptr::addr_of!(data[1].0);
    __miragent_observe("obs1", (via_ref(base) == expected, direct_raw(base) == expected), (true, true), (false, true));
}

// 观察 2：指向堆上元组（Box）的指针：两个函数都返回字段 0 的地址
#[test]
fn keep_heap_tuple_field_zero() {
    let pair = Box::new((40, 41));
    let base = &*pair as *const (i32, i32);
    let expected = std::ptr::addr_of!(pair.0);
    __miragent_observe("obs2", (via_ref(base) == expected, direct_raw(base) == expected), (true, true), (true, false));
}

// 观察 3：没有来源的指针只交给 direct_raw：只做地址计算，返回的地址不变
#[test]
fn keep_no_provenance_address_only() {
    let dangling = std::ptr::without_provenance::<(i32, i32)>(0x10);
    __miragent_observe("obs3", direct_raw(dangling) as usize, 16, 20);
}
