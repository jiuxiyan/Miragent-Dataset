// Preservation tests for M-108.






#[test]
fn keep_call_completes_on_large_magnitudes() {
    let mut completed = 0;
    for x in [1000, -1000, 1 << 20, -(1 << 20), 65535, -65536, i32::MIN + 1, i32::MAX - 1] {
        let ok = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| change_arg(S(x)))).is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs1", completed, 8, 7);
}


#[test]
fn keep_call_completes_on_small_values() {
    let mut completed = 0;
    for x in [1, 2, 3, 4, 5, 6, 8, 9, -2, -3] {
        let ok = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| change_arg(S(x)))).is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs2", completed, 10, 9);
}


#[test]
fn keep_caller_state_unchanged() {
    let kept = S(5);
    let mut completed = 0;
    for x in [11, -11] {
        let ok = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| change_arg(S(x)))).is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs3", (completed, kept.0), (2, 5), (2, 0));
}
