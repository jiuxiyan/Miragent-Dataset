// Preservation tests for M-025.





#[test]
fn keep_equal_values_still_zeroes_x() {
    let mut x = 3;
    let y = 3;
    let p = &mut x as *mut i32;
    inner(p, &y);
    __miragent_observe("obs1", (x, y), (0, 3), (3, 3));
}


#[test]
fn keep_heap_pointee_zeroed_neighbours_kept() {
    let mut v = vec![11, 22];
    let y = 4;
    let p = v.as_mut_ptr();
    inner(p, &y);
    __miragent_observe("obs2", (v[0], v[1], y), (0, 22, 4), (1, 22, 4));
}


#[test]
fn keep_same_allocation_disjoint_positions() {
    let mut a = [11, 22];
    let p = a.as_mut_ptr();
    inner(p, &a[1]);
    __miragent_observe("obs3", (a[0], a[1]), (0, 22), (11, 0));
}
