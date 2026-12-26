



fn foo(_: Option<&i32>) {}

fn main() {
    let x = &mut 42;
    let xraw = x as *mut _;
    let optional_ref = unsafe { Some(&*xraw) };
    unsafe { *xraw = 42 };
    foo(optional_ref);


}
