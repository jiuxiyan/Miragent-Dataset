// Preservation tests for M-029.






#[test]
fn keep_leaked_pointer_is_written() {
    let mut probe = 1;
    unsafe {
        LEAK = &mut probe as *mut i32;
        unknown_code_2();
    }
    __miragent_observe("obs1", probe, 7, 1);
}


#[test]
fn keep_write_lands_only_on_the_pointed_element() {
    let mut cells = [1, 2, 3];
    unsafe {
        LEAK = &mut cells[1] as *mut i32;
        unknown_code_2();
    }
    __miragent_observe("obs2", cells, [1, 7, 3], [1, 7, 7]);
}


#[test]
fn keep_write_reaches_each_new_target() {
    let mut first = 0;
    let mut second = Box::new(4);
    unsafe {
        LEAK = &mut first as *mut i32;
        unknown_code_2();
        LEAK = &mut *second as *mut i32;
        unknown_code_2();
    }
    __miragent_observe("obs3", (first, *second), (7, 7), (7, 4));
}
