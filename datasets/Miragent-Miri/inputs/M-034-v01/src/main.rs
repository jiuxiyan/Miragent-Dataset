



fn foo(_: &i32) {}

fn main() {
    let x = &mut 42;
    let xraw = x as *mut _;
    let item_ref = unsafe { &*xraw };
    unsafe { *xraw = 42 };
    foo(item_ref);


}
