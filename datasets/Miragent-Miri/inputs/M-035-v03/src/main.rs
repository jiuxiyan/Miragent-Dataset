



fn foo(_: Option<&i32>) {}

fn main() {
    let mut local_value = 42;
    let x = &mut local_value;
    let xraw = x as *mut _;
    let some_xref = unsafe { Some(&*xraw) };
    unsafe { *xraw = 42 };
    foo(some_xref);


}
