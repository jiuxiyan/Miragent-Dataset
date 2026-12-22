// Preservation tests for M-010.




#[test]
fn keep_retarget_moves_to_target() {
    let old = 123u32;
    let mut alias = &old;
    let mut target = 307u32;
    retarget(&mut alias, &mut target);
    __miragent_observe("obs1", *alias, 307, 123);
    __miragent_observe("obs2", std::ptr::eq(alias, &target), true, false);
    __miragent_observe("obs3", target, 307, 123);
}


#[test]
fn keep_retarget_retargets_equal_values() {
    let old = 307u32;
    let mut alias = &old;
    let mut target = 307u32;
    retarget(&mut alias, &mut target);
    __miragent_observe("obs4", std::ptr::eq(alias, &target), true, false);
}
