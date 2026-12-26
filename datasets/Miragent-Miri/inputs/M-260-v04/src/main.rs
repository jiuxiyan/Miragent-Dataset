



use std::cell::RefCell;
use std::{mem, ptr};

#[rustfmt::skip]
fn main() {
    let rc = RefCell::new(0);
    let mut refmut;
    refmut = rc.borrow_mut();
    let xref: &mut i32 = &mut *refmut;
    let xshr = &rc;
    let _val = *xref;
    mem::forget(unsafe { ptr::read(xshr) });
    let _val = *xref;

}
