



fn main() {
    let x = &mut 42;
    let xraw = x as *mut _;
    let xref = unsafe { &mut *xraw };
    let xref_in_mem;
    xref_in_mem = Box::new(xref);
    let _val = unsafe { *xraw };
    let _val = *xref_in_mem;
}
