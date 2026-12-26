fn inner(x: *mut i32, _y: &mut i32) {



    let _val = unsafe { *x };
}

fn main() {
    let mut x = 0;
    let xraw;
    xraw = &mut x as *mut _;
    let value_ref = unsafe { &mut *xraw };
    inner(xraw, value_ref);
}
