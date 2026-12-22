// Preservation tests for M-304.




#[test]
fn keep_a_writes_the_byte_before_x() {
    let mut data = [5u8, 9];
    let mut orig = 3u8;
    unsafe { access_after_sub_1(&mut data[1], &mut orig) };
    __miragent_observe("obs1", data, [42, 9], [9, 42]);
    __miragent_observe("obs2", orig, 3, 42);
}


#[test]
fn keep_b_keeps_x_and_the_read_location() {
    let mut data = [0u8, 255];
    let mut orig = 7u8;
    unsafe { access_after_sub_1(&mut data[1], &mut orig) };
    __miragent_observe("obs3", data, [42, 255], [42, 0]);
    __miragent_observe("obs4", orig, 7, 0);
}
