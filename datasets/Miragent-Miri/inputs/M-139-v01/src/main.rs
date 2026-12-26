#![feature(core_intrinsics)]
fn main() {

    let (dividend, divisor): (i64, i64) = (i64::MIN, -1);
    unsafe { std::intrinsics::exact_div(dividend, divisor) };
}
