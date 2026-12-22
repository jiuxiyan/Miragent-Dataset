// Preservation tests for M-384.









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
fn keep_variants_keep_their_discriminants() {
    let tags = [Foo::A as i32, Foo::B as i32, Foo::C as i32, Foo::D as i32];
    __miragent_observe("obs2", tags, [0, 1, 2, 3], [1, 2, 3, 4]);
}
