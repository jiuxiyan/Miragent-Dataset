// Preservation tests for M-247.





#[test]
fn keep_entry_completes_repeatedly() {
    let mut completed = 0;
    for _ in 0..8 {
        let ok = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| { main(); })).is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs1", completed, 8, 7);
}



#[test]
fn keep_invariants_of_packed_layout() {
    __miragent_observe(
        "obs2",
        (
            std::mem::align_of::<Data>(),
            std::mem::offset_of!(Data, pad),
            std::mem::offset_of!(Data, ptr),
            std::mem::size_of::<Data>() == 1 + std::mem::size_of::<&'static i32>(),
        ),
        (1, 0, 1, true),
        (8, 8, 0, false),
    );
}


#[test]
fn keep_pointer_field_targets_g() {
    let w = Wrapper { align: 0, data: Data { pad: 0, ptr: &G } };
    let p = w.data.ptr;
    __miragent_observe("obs3", (*p, std::ptr::eq(p, &G)), (0, true), (0, false));
}
