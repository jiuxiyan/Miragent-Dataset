


#![allow(invalid_reference_casting)]

fn main() {
    let target = Box::new(42);
    let value_ref = &*target;
    {
        let x: *mut u32 = value_ref as *const _ as *mut _;
        unsafe { *x = 42 };


    }
    let _x = *value_ref;
}
