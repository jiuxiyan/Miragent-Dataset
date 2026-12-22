// Preservation tests for M-110.




#[test]
fn keep_constant_return_across_pointees() {
    let mut first = -256;
    let mut second = 100;
    let mut third = 1000;
    let results = (myfun(&mut first), myfun(&mut second), myfun(&mut third));
    __miragent_observe("obs1", results, (13, 13, 13), (-256, 100, 1000));
}


#[test]
fn keep_pointer_from_shared_reference_only_read() {
    let value = -13;
    let ptr = &value as *const i32 as *mut i32;
    let result = myfun(ptr);
    __miragent_observe("obs2", (result, value), (13, -13), (13, 0));
}


#[test]
fn keep_single_digit_pointee_unchanged() {
    let mut value = 5;
    let result = myfun(&mut value);
    __miragent_observe("obs3", (result, value), (13, 5), (5, 5));
}
