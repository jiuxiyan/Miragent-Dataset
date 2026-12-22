// Preservation tests for M-111.




#[test]
fn keep_result_and_pointee_are_separate() {
    let mut target = 7;
    let result = myfun(&raw mut target);
    __miragent_observe("obs1", (result, target), (13, 0), (0, 13));
}


#[test]
fn keep_write_is_confined_to_pointee() {
    let mut data = [7, 8, 9];
    let returned = myfun(&raw mut data[1]);
    __miragent_observe("obs2", (returned, data), (13, [7, 0, 9]), (13, [0, 0, 9]));
}


#[test]
fn keep_writes_through_heap_pointer() {
    let mut boxed = Box::new(21);
    let returned = myfun(&raw mut *boxed);
    __miragent_observe("obs3", (returned, *boxed), (13, 0), (13, 21));
}
