



fn main() {
    let mut local_value = 42;
    let x = &mut local_value;
    let xraw = x as *mut _;
    let xref = unsafe { &mut *xraw };
    let xref_in_mem = Box::new(xref);
    let _val = unsafe { *xraw };
    let _val = *xref_in_mem;
}
