// Preservation tests for M-170.





#[test]
fn keep_a_offset_subslice_and_empty_slice() {
    let x = [3i32; 11];
    let p: *const [i32] = &x[2..9];
    let q: *const [i32] = &x[..0];
    __miragent_observe(
        "obs1",
        (unsafe { deref_meta(&p) }, unsafe { deref_meta(&q) }),
        (7, 0),
        (6, 0),
    );
}


#[test]
fn keep_b_counts_elements_not_bytes() {
    let data = [10i32, 20, 30, 40];
    let p: *const [i32] = &data;
    __miragent_observe("obs2", unsafe { deref_meta(&p) }, 4, 16);
}


#[test]
fn keep_c_long_slice_is_not_truncated() {
    let big = [0i32; 300];
    let p: *const [i32] = &big;
    let slot = std::mem::MaybeUninit::new(p);
    __miragent_observe("obs3", unsafe { deref_meta(slot.as_ptr().cast()) }, 300, 44);
}
