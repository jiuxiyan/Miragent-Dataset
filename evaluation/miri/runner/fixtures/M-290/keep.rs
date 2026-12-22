// 新增独立普通行为检查（M-290，direct 范围）。只用保留接口 unsafe_cell_get 与标准库。
// 每个测试只在合法输入上调用接口：返回的引用最后一次使用之前不经单元格自身的指针访问，
// 这些输入对原版与参考都有定义，所以可以在原版与参考上做双端正对照。
// 观察按测试名排序后的执行顺序登记：keep_a、keep_b、keep_c、keep_d、keep_e。

// 观察 1、2：返回的引用与单元格的存储地址相同，读到的是单元格的当前值
#[test]
fn keep_a_aliases_cell_and_reads_value() {
    let cell = std::cell::UnsafeCell::new(5i32);
    let raw = cell.get();
    let r = unsafe { unsafe_cell_get(&cell) };
    __miragent_observe("obs1", r as *mut i32 == raw, true, false);
    __miragent_observe("obs2", *r, 5, 0);
}

// 观察 3、4：经返回的引用写入后，经同一引用与经单元格自身的指针都读到新值
#[test]
fn keep_b_write_through_reference_reaches_cell() {
    let cell = std::cell::UnsafeCell::new(5i32);
    let r = unsafe { unsafe_cell_get(&cell) };
    *r = 9;
    __miragent_observe("obs3", *r, 9, 5);
    __miragent_observe("obs4", unsafe { *cell.get() }, 9, 5);
}

// 观察 5–7：main 里的嵌套形状，T = UnsafeCell<i32>
#[test]
fn keep_c_nested_cell_shares_inner_storage() {
    let outer = std::cell::UnsafeCell::new(std::cell::UnsafeCell::new(3i32));
    let inner = unsafe { unsafe_cell_get(&outer) };
    __miragent_observe("obs5", inner as *mut std::cell::UnsafeCell<i32> == outer.get(), true, false);
    __miragent_observe("obs6", unsafe { *inner.get() }, 3, 0);
    unsafe { *inner.get() = 4; }
    __miragent_observe("obs7", unsafe { *(*outer.get()).get() }, 4, 3);
}

// 观察 8、9：其他类型宽度与边界值；后一次调用看得到前一次写入
#[test]
fn keep_d_later_call_sees_earlier_write() {
    let cell = std::cell::UnsafeCell::new(u64::MAX);
    let r = unsafe { unsafe_cell_get(&cell) };
    __miragent_observe("obs8", *r, u64::MAX, 0);
    *r = 1 << 40;
    __miragent_observe("obs9", *unsafe { unsafe_cell_get(&cell) }, 1 << 40, u64::MAX);
}

// 观察 10、11：泛型元组的读取与写入
#[test]
fn keep_e_tuple_elements_alias() {
    let cell = std::cell::UnsafeCell::new((1u8, 2u16));
    let r = unsafe { unsafe_cell_get(&cell) };
    __miragent_observe("obs10", (r.0, r.1), (1, 2), (0, 0));
    r.0 = 7;
    __miragent_observe("obs11", unsafe { *cell.get() }, (7, 2), (1, 2));
}
