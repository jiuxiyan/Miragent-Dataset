// Preservation tests for M-021.





#[test]
fn keep_a_store_is_seen_through_deriving_ref() {
    let mut x = -371i32;
    let xref = &mut x;
    let p: *mut i32 = xref;
    callee(p);
    let through = *xref;
    let direct = x;
    __miragent_observe("obs1", (through, direct), (15i32, 15), (0i32, 0));
}


#[test]
fn keep_b_store_lands_only_on_target() {
    let mut data = [7i32, -1, 9];
    let p: *mut i32 = &mut data[1];
    callee(p);
    __miragent_observe("obs2", data, [7i32, 15, 9], [7i32, -1, 15]);
}


#[test]
fn keep_c_store_reaches_each_new_target() {
    let mut a = 3i32;
    let mut b = Box::new(4i32);
    let p: *mut i32 = &mut a;
    callee(p);
    let q: *mut i32 = &mut *b;
    callee(q);
    __miragent_observe("obs3", (a, *b), (15i32, 15), (15i32, 4));
}
