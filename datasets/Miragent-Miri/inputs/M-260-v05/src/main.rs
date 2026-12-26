



use std::cell::RefCell;
use std::{mem, ptr};

#[rustfmt::skip]
fn main() {
    let rc = RefCell::new(0);
    let mut refmut = rc.borrow_mut();
    let (xref, xshr): (&mut i32, _) = (&mut *refmut, &rc);
    let _val = *xref;
    mem::forget(unsafe { ptr::read(xshr) });
    let _val = *xref;

}
