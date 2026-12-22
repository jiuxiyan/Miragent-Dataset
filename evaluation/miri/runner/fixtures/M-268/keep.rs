// Preservation tests for M-268.





#[test]
fn keep_a_aliases_cell_and_reads_value() {
    let cell = std::cell::UnsafeCell::new(5i32);
    let raw = cell.get();
    let r = unsafe { unsafe_cell_get(&cell) };
    __miragent_observe("obs1", r as *mut i32 == raw, true, false);
    __miragent_observe("obs2", *r, 5, 0);
}


#[test]
fn keep_b_write_through_reference_reaches_cell() {
    let cell = std::cell::UnsafeCell::new(5i32);
    let r = unsafe { unsafe_cell_get(&cell) };
    *r = 9;
    __miragent_observe("obs3", *r, 9, 5);
    __miragent_observe("obs4", unsafe { *cell.get() }, 9, 5);
}


#[test]
fn keep_c_nested_cell_shares_inner_storage() {
    let outer = std::cell::UnsafeCell::new(std::cell::UnsafeCell::new(3i32));
    let inner = unsafe { unsafe_cell_get(&outer) };
    __miragent_observe("obs5", inner as *mut std::cell::UnsafeCell<i32> == outer.get(), true, false);
    __miragent_observe("obs6", unsafe { *inner.get() }, 3, 0);
    unsafe { *inner.get() = 4; }
    __miragent_observe("obs7", unsafe { *(*outer.get()).get() }, 4, 3);
}


#[test]
fn keep_d_later_call_sees_earlier_write() {
    let cell = std::cell::UnsafeCell::new(u64::MAX);
    let r = unsafe { unsafe_cell_get(&cell) };
    __miragent_observe("obs8", *r, u64::MAX, 0);
    *r = 1 << 40;
    __miragent_observe("obs9", *unsafe { unsafe_cell_get(&cell) }, 1 << 40, u64::MAX);
}


#[test]
fn keep_e_tuple_elements_alias() {
    let cell = std::cell::UnsafeCell::new((1u8, 2u16));
    let r = unsafe { unsafe_cell_get(&cell) };
    __miragent_observe("obs10", (r.0, r.1), (1, 2), (0, 0));
    r.0 = 7;
    __miragent_observe("obs11", unsafe { *cell.get() }, (7, 2), (1, 2));
}
