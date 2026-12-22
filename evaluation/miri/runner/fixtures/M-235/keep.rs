// Preservation tests for M-235.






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
fn keep_variants_preserve_payloads() {
    let a = E::Var1(usize::MAX - 1);
    let b = E::Var2(7);
    let (x, y) = match (a, b) {
        (E::Var1(x), E::Var2(y)) => (x, y),
        _ => (0, 0),
    };
    __miragent_observe("obs2", (x, y), (usize::MAX - 1, 7), (7, usize::MAX - 1));
}
