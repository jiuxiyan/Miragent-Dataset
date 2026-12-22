// Preservation tests for M-275.






#[test]
fn keep_a_store_through_addr_of_mut_pointer() {
    let mut x = 134;
    thread_2(SendPtr(std::ptr::addr_of_mut!(x)));
    __miragent_observe("obs1", x, 5, 134);
}


#[test]
fn keep_b_thread_1_preserves_pointee() {
    let mut x = 9;
    thread_1(SendPtr(std::ptr::addr_of_mut!(x)));
    __miragent_observe("obs2", x, 9, 5);
}


#[test]
fn keep_c_write_after_thread_1_same_pointer() {
    let mut x = 200;
    let p = SendPtr(std::ptr::addr_of_mut!(x));
    thread_1(p);
    thread_2(p);
    __miragent_observe("obs3", x, 5, 205);
}
