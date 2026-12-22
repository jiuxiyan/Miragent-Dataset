// Preservation tests for M-250.






#[test]
fn keep_published_byte_survives_repeated_drops() {
    let mut byte = 9u8;
    for _ in 0..8 {
        unsafe {
            P = core::ptr::addr_of_mut!(byte);
            let value = (HasDrop, 0u8);
            drop(value);
        }
    }
    __miragent_observe("obs1", byte, 9, 0);
}


#[test]
fn keep_tuple_drop_in_place_keeps_published_state() {
    let mut byte = 7u8;

    let mut value = core::mem::ManuallyDrop::new((HasDrop, 0u8));
    unsafe {
        let published = core::ptr::addr_of_mut!(byte);
        P = published;
        core::ptr::drop_in_place(core::ptr::addr_of_mut!(value) as *mut (HasDrop, u8));
        let unchanged = P == published;
        __miragent_observe("obs2", (byte, unchanged), (7, true), (7, false));
    }
}


#[test]
fn keep_value_drop_leaves_published_byte() {
    let mut byte = 5u8;
    let mut completed = 0;
    for _ in 0..8 {
        unsafe {
            P = core::ptr::addr_of_mut!(byte);
            drop(HasDrop);
        }
        completed += 1;
    }
    __miragent_observe("obs3", (completed, byte), (8, 5), (8, 0));
}
