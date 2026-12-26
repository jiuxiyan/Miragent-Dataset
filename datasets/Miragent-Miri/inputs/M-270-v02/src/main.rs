



fn main() {
    let x = &mut 42;
    let xraw;
    xraw = x as *mut _;
    let value_ref = unsafe { &mut *xraw };
    let xref_in_mem = Box::new(value_ref);
    let _val = unsafe { *xraw };
    let _val = *xref_in_mem;
}
