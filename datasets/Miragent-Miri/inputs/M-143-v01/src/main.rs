#![feature(core_intrinsics)]

fn main() {
    let (factor, multiplier): (f32, f32) = (3.4f32, f32::INFINITY);
    unsafe {
        let _x: f32 = core::intrinsics::fmul_fast(factor, multiplier);
    }
}
