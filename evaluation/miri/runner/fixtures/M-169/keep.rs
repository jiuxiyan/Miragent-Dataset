// Preservation tests for M-169.





#[test]
fn keep_a_whole_array_length() {
    let data = [7i32, 11, 13, 17, 19];
    let whole: *const [i32] = &data;
    __miragent_observe("obs1", unsafe { deref_meta(&whole) }, 5, 4);
}


#[test]
fn keep_b_subslice_and_empty_tail() {
    let data = [1i32, 2, 3, 4, 5, 6];
    let middle: *const [i32] = &data[2..5];
    let tail: *const [i32] = &data[6..];
    __miragent_observe("obs2", unsafe { deref_meta(&middle) }, 3, 6);
    __miragent_observe("obs3", unsafe { deref_meta(&tail) }, 0, 1);
}


#[test]
fn keep_c_long_raw_slice_length() {
    let data = [0i32; 300];
    let long: *const [i32] = std::ptr::slice_from_raw_parts(data.as_ptr(), 300);
    __miragent_observe("obs4", unsafe { deref_meta(&long) }, 300, 44);
}
