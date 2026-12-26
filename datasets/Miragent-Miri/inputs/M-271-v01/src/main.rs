
fn foo(_: &mut i32) {}

fn main() {
    let x = &mut 42;
    let xraw = x as *mut _;
    let item_ref = unsafe { &mut *xraw };
    let _val = unsafe { *xraw };
    foo(item_ref);
}
