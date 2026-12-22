// Preservation tests for M-253.





#[test]
fn keep_do_bad_preserves_extremes() {
    let mut low = i32::MIN;
    low.do_bad();
    __miragent_observe("obs1", low, i32::MIN, 0);
    let mut high = i32::MAX;
    high.do_bad();
    __miragent_observe("obs2", high, i32::MAX, 1);
}


#[test]
fn keep_do_bad_via_qualified_path() {
    let mut value = 300;
    <i32 as Bad>::do_bad(&mut value);
    __miragent_observe("obs3", value, 300, 44);
}
