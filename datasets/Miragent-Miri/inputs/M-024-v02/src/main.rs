


fn inner(x: *mut i32, _y: &i32) {



    unsafe { *x = 0 };


}

fn main() {
    let mut x = 0;
    let xraw;
    xraw = &mut x as *mut _;
    let value_ref = unsafe { &*xraw };
    inner(xraw, value_ref);
}
