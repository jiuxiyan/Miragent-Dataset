fn inner(x: *mut i32, _y: &mut i32) {



    let _val = unsafe { *x };
}

fn main() {
    let mut x;
    x = 0;
    let xraw = &mut x as *mut _;
    let xref = unsafe { &mut *xraw };
    inner(xraw, xref);
}
