// Preservation tests for M-171.







#[test]
fn keep_a_accepts_nonnull_thin_pointer() {
    let x = 5i32;
    let p = std::mem::MaybeUninit::<*const i32>::new(&x as *const i32);
    let completed = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| unsafe { deref_meta(p.as_ptr()) })).is_ok();
    __miragent_observe("obs1", completed, true, false);
}


#[test]
fn keep_b_accepts_null_thin_pointer() {
    let q = std::ptr::null::<i32>();
    let completed = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| unsafe { deref_meta(&q) })).is_ok();
    __miragent_observe("obs2", completed, true, false);
}


#[test]
fn keep_c_accepts_dangling_thin_pointer() {
    let q = {
        let y = 1i32;
        &y as *const i32
    };
    let completed = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| unsafe { deref_meta(&q) })).is_ok();
    __miragent_observe("obs3", completed, true, false);
}
