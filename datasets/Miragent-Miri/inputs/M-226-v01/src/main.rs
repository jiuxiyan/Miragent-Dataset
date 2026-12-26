


#![allow(invalid_reference_casting)]

fn main() {
    let x = &1;
    let write_target = unsafe { &mut *(x as *const i32 as *mut i32) };
    *write_target = 42;
    assert_eq!(*x, 42);
}
