// Preservation tests for M-272.






#[test]
fn keep_a_read_leaves_registered_slot_unchanged() {
    let mut data = [7u8, 128, 255];
    for slot in data.iter_mut() {
        fun1(slot);
        fun2();
    }
    __miragent_observe("obs1", data, [7, 128, 255], [0, 0, 0]);
}


#[test]
fn keep_b_switching_registration_leaves_both_slots_unchanged() {
    let (mut a, mut b) = (3u8, 200);
    fun1(&mut a);
    fun2();
    fun1(&mut b);
    fun2();
    fun2();
    __miragent_observe("obs2", (a, b), (3, 200), (3, 0));
}


#[test]
fn keep_c_write_before_registration_keeps_written_value() {
    let mut val = 5;
    {
        let r = &mut val;
        *r = 9;
        fun1(r);
        fun2();
    }
    __miragent_observe("obs3", val, 9, 5);
}
