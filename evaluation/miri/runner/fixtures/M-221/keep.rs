// Preservation tests for M-221.





#[test]
fn keep_closure_matches_valid_values() {
    let classify = |r: &E| -> u32 {
        let f = || match r {
            E::V0 => 0,
            E::V1 => 1,
            E::V2(_) => 2,
        };
        f()
    };
    __miragent_observe("obs1", (classify(&E::V0), classify(&E::V1)), (0, 1), (1, 0));
}


#[test]
fn keep_repr_c_layout_unchanged() {
    __miragent_observe(
        "obs2",
        (std::mem::size_of::<E>(), std::mem::align_of::<E>()),
        (4, 4),
        (1, 1),
    );
}
