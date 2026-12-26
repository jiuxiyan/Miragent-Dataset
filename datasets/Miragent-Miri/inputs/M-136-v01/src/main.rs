#![feature(core_intrinsics)]
fn main() {

    let (dividend, divisor): (i32, i32) = (2, 0);
    unsafe { std::intrinsics::exact_div(dividend, divisor) };
}
