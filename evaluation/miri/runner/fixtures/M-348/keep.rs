// Preservation tests for M-348.

// keep_identity_and_value_of_i32 → keep_interior_pointer_targets_that_element →
// keep_successive_results_are_independent → keep_wide_type_value_and_identity →







#[test]
fn keep_identity_and_value_of_i32() {
    let x = -7i32;
    let r = unsafe { raw_to_ref(&x) };
    __miragent_observe("obs1", (*r, std::ptr::eq(r, &x)), (-7, true), (-7, false));
}


#[test]
fn keep_interior_pointer_targets_that_element() {
    let data = [10, 20, 30, 40];
    let middle = unsafe { raw_to_ref(data.as_ptr().add(1)) };
    __miragent_observe("obs2", (*middle, std::ptr::eq(middle, &data[1])), (20, true), (30, true));
    let last = unsafe { raw_to_ref(data.as_ptr().add(3)) };
    __miragent_observe("obs3", (*last, std::ptr::eq(last, &data[3])), (40, true), (30, true));
}


#[test]
fn keep_successive_results_are_independent() {
    let (first, second) = (1i32, 2i32);
    let a = unsafe { raw_to_ref(&first) };
    let b = unsafe { raw_to_ref(&second) };
    __miragent_observe("obs4", (*a, *b), (1, 2), (2, 2));
}


#[test]
fn keep_wide_type_value_and_identity() {
    let x = 4294967297u64;
    let r = unsafe { raw_to_ref(&x) };
    __miragent_observe("obs5", (*r, std::ptr::eq(r, &x)), (4294967297, true), (4294967297, false));
}



#[test]
fn keep_x_field_lives_in_packed_foo() {
    __miragent_observe("obs6", (std::mem::align_of::<Foo>(), std::mem::size_of::<Foo>()), (1, 8), (4, 8));
}
