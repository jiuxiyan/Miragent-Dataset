#![allow(dropping_references)]

fn main() {
    let target = &mut 42;
    let target2;
    target2 = target as *mut _;
    drop(&mut *target);

    unsafe { *target2 = 13 };
    let _val = *target;
}
