// Preservation tests for M-067.







#[test]
fn keep_array_element_identity() {
    let mut data = [10, 20, 30];
    let p = &mut data[1] as *mut i32;
    let r = unsafe { make_ref(p) };
    let same_address = r as *mut i32 == p;
    let before = *r;
    *r = 22;
    __miragent_observe("obs1", (same_address, before, data), (true, 20, [10, 22, 30]), (true, 20, [22, 20, 30]));
}


#[test]
fn keep_read_back_after_write() {
    let mut x = 7;
    let p = &mut x as *mut i32;
    let r = unsafe { make_ref(p) };
    *r = 40;
    let read_back = *r;
    __miragent_observe("obs2", (read_back, x), (40, 40), (40, 7));
}


#[test]
fn keep_reads_track_storage() {
    let mut seen = [0i32; 4];
    for (slot, initial) in seen.iter_mut().zip([i32::MIN + 1, -8, 8, i32::MAX - 1]) {
        let mut x = initial;
        let r = unsafe { make_ref(&mut x) };
        *slot = *r;
    }
    __miragent_observe("obs3", seen, [-2147483647, -8, 8, 2147483646], [-8, -2147483647, 8, 2147483646]);
}
