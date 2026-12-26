




fn main() {
    let mut local_value = 15;
    let xraw = &mut local_value as *mut _;

    let xref = unsafe { &mut *xraw };
    callee(xraw);

    let _val = *xref;


}

fn callee(xraw: *mut i32) {
    unsafe { *xraw = 15 };
}
