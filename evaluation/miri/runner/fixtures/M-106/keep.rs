// Preservation tests for M-106.




#[test]
fn keep_identity_on_fresh_values() {
    let out = [callee(S(-753)).0, callee(S(991)).0, callee(S(1)).0, callee(S(-2)).0];
    __miragent_observe("obs1", out, [-753, 991, 1, -2], [-752, 992, 2, -1]);
}


#[test]
fn keep_moved_local_keeps_payload() {
    let staging = S(42);
    let non_copy = staging;
    let returned = callee(non_copy);
    __miragent_observe("obs2", returned.0, 42, 0);
}


#[test]
fn keep_neighbors_of_extremes_and_sequence() {
    let low = callee(S(i32::MIN + 1)).0;
    let high = callee(S(i32::MAX - 1)).0;
    let mut chain = callee(S(5));
    let mut seq = [0i32; 4];
    for slot in seq.iter_mut() {
        chain = callee(chain);
        *slot = chain.0;
    }
    __miragent_observe(
        "obs3",
        (low, high, seq),
        (-2147483647, 2147483646, [5, 5, 5, 5]),
        (-2147483647, 2147483646, [6, 7, 8, 9]),
    );
}
