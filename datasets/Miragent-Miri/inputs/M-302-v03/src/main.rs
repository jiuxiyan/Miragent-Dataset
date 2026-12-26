







fn foo(nope: &mut i32) {
    *nope = 31;
}

fn main() {
    let mut local_value = 42;
    let x = &mut local_value;
    let xraw = x as *mut _;
    let xref = unsafe { &mut *xraw };
    *xref = 18;
    let _val = unsafe { *xraw };
    foo(xref);
}
