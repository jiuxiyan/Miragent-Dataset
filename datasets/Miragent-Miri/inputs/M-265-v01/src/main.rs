#![allow(invalid_reference_casting)]

fn main() {
    let target;
    target = 42;

    let r#ref = &target;
    let ptr = r#ref as *const _ as *mut _;
    unsafe { *ptr = 42 };
    let _val = *r#ref;
}
