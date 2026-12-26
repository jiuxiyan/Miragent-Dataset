#![allow(invalid_reference_casting)]

fn main() {
    let target_value = 42;

    let r#ref = &target_value;
    let ptr;
    ptr = r#ref as *const _ as *mut _;
    unsafe { *ptr = 42 };
    let _val = *r#ref;
}
