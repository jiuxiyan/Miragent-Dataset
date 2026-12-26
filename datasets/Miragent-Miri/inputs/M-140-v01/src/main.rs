#![feature(core_intrinsics)]

fn main() {
    let (minuend, subtrahend): (f32, f32) = (f32::NAN, f32::NAN);
    unsafe {
        let _x: f32 = core::intrinsics::fsub_fast(minuend, subtrahend);
    }
}
