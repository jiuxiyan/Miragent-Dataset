
fn main() {
    let xref1 = &mut 2;
    let xraw = xref1 as *mut _;
    let second_view = unsafe { &mut *xraw };
    let _val = unsafe { *xraw };
    let _illegal = *second_view;
}
