



use std::cell::RefCell;
use std::{mem, ptr};

#[rustfmt::skip]
fn main() {
    let rc = RefCell::new(0);
    let mut cell_guard = rc.borrow_mut();
    let xref: &mut i32 = &mut *cell_guard;
    let xshr = &rc;
    let _val = *xref;
    mem::forget(unsafe { ptr::read(xshr) });
    let _val = *xref;

}
