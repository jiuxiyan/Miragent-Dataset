// Preservation tests for M-399.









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
fn keep_enum_layout() {
    let layout = (std::mem::size_of::<E>(), std::mem::align_of::<E>());
    __miragent_observe("obs2", layout, (4, 4), (0, 1));
}


#[test]
fn keep_v1_discriminant_is_zero() {
    let tag = unsafe { std::mem::transmute::<E, u32>(E::V1) };
    __miragent_observe("obs3", tag, 0, 1);
}
