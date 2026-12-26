#![feature(core_intrinsics)]
fn main() {

    let operands: (u16, u16) = (2u16, 3);
    unsafe { std::intrinsics::exact_div(operands.0, operands.1) };
}
