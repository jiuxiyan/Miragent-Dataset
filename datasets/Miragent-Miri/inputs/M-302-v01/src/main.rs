







fn foo(nope: &mut i32) {
    *nope = 31;
}

fn main() {
    let x = &mut 42;
    let xraw = x as *mut _;
    let item_ref = unsafe { &mut *xraw };
    *item_ref = 18;
    let _val = unsafe { *xraw };
    foo(item_ref);
}
