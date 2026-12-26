#![allow(dropping_references)]

fn main() {
    let mut local_value = 42;
    let target = &mut local_value;
    let target2 = target as *mut _;
    drop(&mut *target);

    unsafe { *target2 = 13 };
    let _val = *target;
}
