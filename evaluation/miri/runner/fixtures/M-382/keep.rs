// Preservation tests for M-382.







#[test]
fn keep_a_round_trip_nul() {
    let u = MyUninit { uninit: ['\0'] };
    let read = unsafe { u.uninit };
    __miragent_observe("obs1", read, ['\0'], ['A']);
}


#[test]
fn keep_b_round_trip_ascii() {
    let u = MyUninit { uninit: ['A'] };
    let read = unsafe { u.uninit };
    __miragent_observe("obs2", read, ['A'], ['B']);
}


#[test]
fn keep_c_round_trip_max() {
    let u = MyUninit { uninit: [char::MAX] };
    let read = unsafe { u.uninit };
    __miragent_observe("obs3", read, [char::MAX], ['\u{ffff}']);
}


#[test]
fn keep_d_layout() {
    let layout = (std::mem::size_of::<MyUninit>(), std::mem::align_of::<MyUninit>());
    __miragent_observe("obs4", layout, (4, 4), (8, 8));
}
