// Preservation tests for M-366.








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
fn keep_mybox_holds_pointer_and_allocator() {
    let value = 42i32;
    let b = MyBox { ptr: std::ptr::NonNull::from(&value), alloc: MyAlloc(0, 0) };
    let points_to_value = b.ptr == std::ptr::NonNull::from(&value);
    let (a0, a1) = (b.alloc.0, b.alloc.1);
    __miragent_observe("obs2", (points_to_value, a0, a1), (true, 0, 0), (true, 1, 0));
}
