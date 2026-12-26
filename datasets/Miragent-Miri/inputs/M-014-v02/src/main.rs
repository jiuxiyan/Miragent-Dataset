


use std::cell::Cell;
use std::mem;


fn safe(x: &i32, y: &mut Cell<i32>) {

    y.set(1);
    let _load = *x;
}

fn main() {
    let mut x = 0;
    let xref;
    xref = &mut x;
    let xraw: *mut i32 = unsafe { mem::transmute_copy(&xref) };
    let shared_view = &*xref;

    let safe_raw: fn(x: *const i32, y: *mut Cell<i32>) =
        unsafe { mem::transmute::<fn(&i32, &mut Cell<i32>), _>(safe) };
    safe_raw(shared_view, xraw as *mut _);
}
