#![feature(core_intrinsics)]

fn main() {
    let operands: (f32, f32) = (1.0, 0.0);
    unsafe {
        let _x: f32 = core::intrinsics::fdiv_fast(operands.0, operands.1);
    }
}
