// Preservation tests for M-024.





#[test]
fn keep_copy_borrowed_as_shared_reference() {
    let mut x = 3;
    let copy = x;
    let xraw = &mut x as *mut i32;
    let xref = &copy;
    inner(xraw, xref);
    __miragent_observe("obs1", (x, copy), (0, 3), (3, 3));
}


#[test]
fn keep_equal_values_at_distinct_locations() {
    let (mut x, y) = (5, 5);
    inner(&mut x, &y);
    __miragent_observe("obs2", (x, y), (0, 5), (5, 5));
}


#[test]
fn keep_store_confined_to_pointed_element() {
    let mut data = [1, 2, 3];
    inner(&mut data[1] as *mut i32, &data[2]);
    __miragent_observe("obs3", data, [1, 0, 3], [1, 2, 0]);
}
