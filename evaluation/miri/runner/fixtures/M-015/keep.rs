// Preservation tests for M-015.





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
fn keep_write_stays_inside_the_pointed_slot() {
    let mut cells = [1, 2, 3];
    unsafe {
        LEAK = &mut cells[1] as *mut i32;
        unknown_code_2();
    }
    __miragent_observe("obs2", cells, [1, 7, 3], [1, 7, 7]);
}
