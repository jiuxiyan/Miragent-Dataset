// Preservation tests for M-055.









#[test]
fn keep_array_element_field_zero() {
    let data = [(7, 8), (9, 10)];
    let base = &data[1] as *const (i32, i32);
    let expected = std::ptr::addr_of!(data[1].0);
    __miragent_observe("obs1", (via_ref(base) == expected, direct_raw(base) == expected), (true, true), (false, true));
}


#[test]
fn keep_heap_tuple_field_zero() {
    let pair = Box::new((40, 41));
    let base = &*pair as *const (i32, i32);
    let expected = std::ptr::addr_of!(pair.0);
    __miragent_observe("obs2", (via_ref(base) == expected, direct_raw(base) == expected), (true, true), (true, false));
}


#[test]
fn keep_no_provenance_address_only() {
    let dangling = std::ptr::without_provenance::<(i32, i32)>(0x10);
    __miragent_observe("obs3", direct_raw(dangling) as usize, 16, 20);
}
