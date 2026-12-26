







fn foo(nope: &mut i32) {
    *nope = 31;
}

fn main() {
    let x = &mut 42;
    let xraw;
    xraw = x as *mut _;
    let xref = unsafe { &mut *xraw };
    *xref = 18;
    let _val = unsafe { *xraw };
    foo(xref);
}
