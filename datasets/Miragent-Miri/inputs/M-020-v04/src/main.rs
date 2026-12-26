


#![allow(invalid_reference_casting)]

fn main() {
    let target;
    target = Box::new(42);
    let xref = &*target;
    {
        let x: *mut u32 = xref as *const _ as *mut _;
        unsafe { *x = 42 };


    }
    let _x = *xref;
}
