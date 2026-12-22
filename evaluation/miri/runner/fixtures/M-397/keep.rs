// Preservation tests for M-397.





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
fn keep_type_layout() {
    let storage = [0u64; 8];
    let p: *const MySlice = unsafe { std::mem::transmute((storage.as_ptr() as *const u8, 8usize)) };
    let r: &MySlice = unsafe { &*p };
    __miragent_observe("obs2", std::mem::align_of_val(r), 8, 4);
    __miragent_observe("obs3", std::mem::size_of_val(r), 16, 24);
}
