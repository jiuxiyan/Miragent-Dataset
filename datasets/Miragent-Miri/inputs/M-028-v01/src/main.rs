





fn main() {
    let x = &mut 42;
    let xraw = x as *mut _;
    let xref = unsafe { &*xraw };
    let xref_in_mem;
    xref_in_mem = Box::new(xref);
    unsafe { *xraw = 42 };
    let _val = *xref_in_mem;


}
