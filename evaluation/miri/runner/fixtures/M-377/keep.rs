// Preservation tests for M-377.







#[test]
fn keep_a_round_trip_true() {
    let u = MyUninit { uninit: [true] };
    let read = unsafe { u.uninit };
    __miragent_observe("obs1", read, [true], [false]);
}


#[test]
fn keep_b_round_trip_false() {
    let u = MyUninit { uninit: [false] };
    let read = unsafe { u.uninit };
    __miragent_observe("obs2", read, [false], [true]);
}


#[test]
fn keep_c_layout() {
    let layout = (std::mem::size_of::<MyUninit>(), std::mem::align_of::<MyUninit>());
    __miragent_observe("obs3", layout, (1, 1), (4, 4));
}
