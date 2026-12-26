


use std::mem;

fn f() {}

fn main() {
    let x: fn();
    x = f;
    let y: *mut u8 = unsafe { mem::transmute(x) };
    let y = y.wrapping_offset(1);
    let x: fn() = unsafe { mem::transmute(y) };
    x();
}
