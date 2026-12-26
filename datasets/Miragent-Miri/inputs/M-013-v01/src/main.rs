

use std::mem;

fn safe(x: &mut i32, y: &i32) {

    *x = 1;
    let _v = *y;
}

fn main() {
    let mut x;
    x = 0;
    let xref = &mut x;
    let raw_view: *mut i32 = unsafe { mem::transmute_copy(&xref) };
    let xshr = &*xref;

    let safe_raw: fn(x: *mut i32, y: *const i32) =
        unsafe { mem::transmute::<fn(&mut i32, &i32), _>(safe) };
    safe_raw(raw_view, xshr);
}
