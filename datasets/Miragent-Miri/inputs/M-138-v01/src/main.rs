#![feature(core_intrinsics)]
fn main() {

    struct Operands { dividend: i8, divisor: i8 }
    let operands = Operands { dividend: -19i8, divisor: 2 };
    unsafe { std::intrinsics::exact_div(operands.dividend, operands.divisor) };
}
