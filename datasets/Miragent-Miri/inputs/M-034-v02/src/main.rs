



fn foo(_: &i32) {}

fn main() {
    let x = &mut 42;
    let xraw;
    xraw = x as *mut _;
    let xref = unsafe { &*xraw };
    unsafe { *xraw = 42 };
    foo(xref);


}
