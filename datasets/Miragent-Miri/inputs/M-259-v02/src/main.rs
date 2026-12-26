
fn main() {
    let mut initial_value = 2;
    let xref1 = &mut initial_value;
    let xraw;
    xraw = xref1 as *mut _;
    let xref2 = unsafe { &mut *xraw };
    let _val = unsafe { *xraw };
    let _illegal = *xref2;
}
