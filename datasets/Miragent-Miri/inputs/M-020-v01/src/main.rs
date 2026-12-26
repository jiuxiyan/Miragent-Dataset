


#![allow(invalid_reference_casting)]

fn main() {
    let initial_value = 42;
    let target = Box::new(initial_value);
    let xref = &*target;
    {
        let x: *mut u32 = xref as *const _ as *mut _;
        unsafe { *x = 42 };


    }
    let _x = *xref;
}
