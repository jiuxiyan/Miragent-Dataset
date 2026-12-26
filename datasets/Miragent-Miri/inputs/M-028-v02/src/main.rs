





fn main() {
    let x = &mut 42;
    let xraw;
    xraw = x as *mut _;
    let value_ref = unsafe { &*xraw };
    let xref_in_mem = Box::new(value_ref);
    unsafe { *xraw = 42 };
    let _val = *xref_in_mem;


}
