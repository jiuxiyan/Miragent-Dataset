
fn main() {
    let mut x;
    x = 2;
    let xref1 = &mut x;
    let xraw = xref1 as *mut _;
    let xref2 = unsafe { &mut *xraw };
    let _val = unsafe { *xraw };
    let _illegal = *xref2;
}
