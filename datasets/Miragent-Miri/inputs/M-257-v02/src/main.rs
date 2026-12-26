


#[rustfmt::skip]
fn main() {
    let mut x = 15;
    let xraw;
    xraw = &mut x as *mut _;
    let value_ref = unsafe { &mut *xraw };
    callee(xraw);
    let _val = *value_ref;

}

fn callee(xraw: *mut i32) {


    let shr = unsafe { &*xraw };
    let _val = *shr;
}
