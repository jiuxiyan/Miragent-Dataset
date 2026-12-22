// Preservation tests for M-022.





#[test]
fn keep_a_pair_of_locals() {
    let mut a = 5u32;
    let mut b = 40u32;
    let p: *mut u32 = &mut b;
    let r = foo(&mut a, p);
    __miragent_observe("obs1", (r, a, b), (1u32, 1u32, 2u32), (2u32, 2u32, 1u32));
}


#[test]
fn keep_b_slot_inside_an_array() {
    let mut a = 0u32;
    let mut data = [7u32, 8, 9];
    let r = foo(&mut a, &mut data[1] as *mut u32);
    __miragent_observe("obs2", (r, data), (1u32, [7u32, 2, 9]), (1u32, [2u32, 8, 9]));
}


#[test]
fn keep_c_heap_target() {
    let mut a = u32::MAX;
    let mut b = Box::new(u32::MAX);
    let r = foo(&mut a, &mut *b as *mut u32);
    __miragent_observe("obs3", (r, a, *b), (1u32, 1u32, 2u32), (1u32, 1u32, u32::MAX));
}
