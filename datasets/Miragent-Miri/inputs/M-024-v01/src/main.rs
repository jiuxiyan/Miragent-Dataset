


fn inner(x: *mut i32, _y: &i32) {



    unsafe { *x = 0 };


}

fn main() {
    let mut x;
    x = 0;
    let xraw = &mut x as *mut _;
    let xref = unsafe { &*xraw };
    inner(xraw, xref);
}
