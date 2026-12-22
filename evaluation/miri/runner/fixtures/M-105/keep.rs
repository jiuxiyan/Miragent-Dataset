// Preservation tests for M-105.







#[test]
fn keep_accepts_witness_42_across_values() {
    let mut completed = 0;
    for y in [i32::MIN, -7, -1, 0, 1, 41, 42, 43, i32::MAX] {
        let ok = std::panic::catch_unwind(|| callee(S(42), S(y))).is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs1", completed, 9, 8);
}


#[test]
fn keep_rejects_other_witnesses() {
    let rejected = |witness: i32| {
        std::panic::catch_unwind(|| callee(S(witness), S(0))).is_err()
    };
    __miragent_observe(
        "obs2",
        (rejected(41), rejected(43), rejected(-1)),
        (true, true, true),
        (false, false, false),
    );
}
