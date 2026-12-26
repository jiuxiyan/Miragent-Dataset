





fn main() {
    let mut local_value = 42;
    let x = &mut local_value;
    let xraw = x as *mut _;
    let xref = unsafe { &*xraw };
    let xref_in_mem = Box::new(xref);
    unsafe { *xraw = 42 };
    let _val = *xref_in_mem;


}
