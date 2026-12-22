// Preservation tests for M-294.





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
fn keep_legal_boundary_inputs_return() {
    let mut completed = 0;
    for x in [0u32, i32::MAX as u32] {
        let ok = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| { f(x); })).is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs2", completed, 2, 1);
}


#[test]
fn keep_legal_in_domain_inputs_return() {
    let mut completed = 0;
    for x in [7u32, 255, 65_536, 1 << 30] {
        let ok = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| { f(x); })).is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs3", completed, 4, 3);
}
