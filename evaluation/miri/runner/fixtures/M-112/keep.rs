// Preservation tests for M-112.




#[test]
fn keep_delegation_returns_and_writes() {
    let mut slot = 13;
    let returned = myfun(&mut slot);
    __miragent_observe("obs1", (returned, slot), (13, 0), (13, 13));
}


#[test]
fn keep_direct_callee_on_boundary_values() {
    let mut low = i32::MIN;
    let mut high = i32::MAX;
    let from_low = myfun2(&mut low);
    let from_high = myfun2(&mut high);
    __miragent_observe("obs2", (from_low, low, from_high, high), (13, 0, 13, 0), (0, 0, 0, 0));
}


#[test]
fn keep_write_is_confined_to_the_pointee() {
    let mut buffer = [11, 22, 33];
    let returned = myfun(&mut buffer[1]);
    __miragent_observe("obs3", (returned, buffer), (13, [11, 0, 33]), (13, [0, 22, 33]));
}
