// Preservation tests for M-391.






#[test]
fn keep_valid_range_leaves_zero_as_a_niche() {
    let sizes = (
        std::mem::size_of::<Option<NonZero<u32>>>(),
        std::mem::size_of::<Option<u32>>(),
    );
    __miragent_observe("obs1", sizes, (4, 8), (8, 8));
}
