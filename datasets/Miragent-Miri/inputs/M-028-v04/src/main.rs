





fn main() {
    let input_ref = &mut 42;
    let xraw = input_ref as *mut _;
    let xref = unsafe { &*xraw };
    let boxed_reference = Box::new(xref);
    unsafe { *xraw = 42 };
    let _val = *boxed_reference;


}
