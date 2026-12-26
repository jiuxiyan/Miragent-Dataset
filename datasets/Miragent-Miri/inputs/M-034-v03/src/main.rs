



fn foo(_: &i32) {}

fn main() {
    let mut local_value = 42;
    let x = &mut local_value;
    let xraw = x as *mut _;
    let xref = unsafe { &*xraw };
    unsafe { *xraw = 42 };
    foo(xref);


}
