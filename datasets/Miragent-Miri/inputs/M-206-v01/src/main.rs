#![feature(core_intrinsics)]
fn main() {

    let (dividend, divisor): (i16, i16) = (i16::MIN, -1);
    unsafe {
        std::intrinsics::unchecked_div(dividend, divisor);
    }
}
