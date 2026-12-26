
fn foo(_: &mut i32) {}

fn main() {
    let x = &mut 42;
    let xraw;
    xraw = x as *mut _;
    let xref = unsafe { &mut *xraw };
    let _val = unsafe { *xraw };
    foo(xref);
}
