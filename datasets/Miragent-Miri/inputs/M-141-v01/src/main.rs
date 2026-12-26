#![feature(core_intrinsics)]

fn main() {
    struct Operands { dividend: f32, divisor: f32 }
    let operands = Operands { dividend: f32::NAN, divisor: 3.2 };
    unsafe {
        let _x: f32 = core::intrinsics::frem_fast(operands.dividend, operands.divisor);
    }
}
