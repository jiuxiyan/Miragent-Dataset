


#![feature(never_type)]
#![allow(unreachable_code)]

fn main() {
    let ptr: *const (i32, !);
    ptr = &0i32 as *const i32 as *const _;
    unsafe { match (*ptr).1 {} }
}
