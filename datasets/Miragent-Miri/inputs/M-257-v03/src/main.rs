


#[rustfmt::skip]
fn main() {
    let mut initial_value = 15;
    let xraw = &mut initial_value as *mut _;
    let xref = unsafe { &mut *xraw };
    callee(xraw);
    let _val = *xref;

}

fn callee(xraw: *mut i32) {


    let shared_view = unsafe { &*xraw };
    let _val = *shared_view;
}
