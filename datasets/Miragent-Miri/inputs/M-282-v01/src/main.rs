


#[rustfmt::skip]
fn main() {
    let mut x;
    x = 15;
    let xraw = &mut x as *mut _;
    let xref = unsafe { &mut *xraw };
    callee(xraw);
    let _val = *xref;

}

#[track_caller]
fn callee(xraw: *mut i32) {
    let _val = unsafe { *xraw };
}
