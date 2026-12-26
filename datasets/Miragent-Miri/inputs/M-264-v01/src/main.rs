#![allow(dropping_references)]

fn main() {
    let target_ref = &mut 42;
    let target2 = target_ref as *mut _;
    drop(&mut *target_ref);

    unsafe { *target2 = 13 };
    let _val = *target_ref;
}
