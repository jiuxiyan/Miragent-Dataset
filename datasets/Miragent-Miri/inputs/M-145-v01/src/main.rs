#![feature(core_intrinsics)]

use std::intrinsics::float_to_int_unchecked;

fn main() {
    // f32 sample: f32::NEG_INFINITY
    let sample_bytes: [u8; 4] = [0xff, 0x80, 0x00, 0x00];
    let sample = f32::from_be_bytes(sample_bytes);
    unsafe {
        float_to_int_unchecked::<f32, i32>(sample);
    }
}
