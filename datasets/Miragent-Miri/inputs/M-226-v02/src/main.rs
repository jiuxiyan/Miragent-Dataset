


#![allow(invalid_reference_casting)]

fn main() {
    let x = &1;
    let y;
    y = unsafe { &mut *(x as *const i32 as *mut i32) };
    *y = 42;
    assert_eq!(*x, 42);
}
