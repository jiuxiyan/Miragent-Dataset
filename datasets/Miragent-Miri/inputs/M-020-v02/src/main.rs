


#![allow(invalid_reference_casting)]

fn main() {
    let target_value = Box::new(42);
    let xref = &*target_value;
    {
        let x: *mut u32;
        x = xref as *const _ as *mut _;
        unsafe { *x = 42 };


    }
    let _x = *xref;
}
