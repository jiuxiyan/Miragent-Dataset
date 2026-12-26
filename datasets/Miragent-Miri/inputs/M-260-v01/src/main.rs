



use std::cell::RefCell;
use std::{mem, ptr};

#[rustfmt::skip]
fn main() {
    let local_cell;
    local_cell = RefCell::new(0);
    let mut refmut = local_cell.borrow_mut();
    let xref: &mut i32 = &mut *refmut;
    let xshr = &local_cell;
    let _val = *xref;
    mem::forget(unsafe { ptr::read(xshr) });
    let _val = *xref;

}
