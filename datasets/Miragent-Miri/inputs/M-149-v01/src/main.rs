#![feature(core_intrinsics)]

use std::intrinsics::float_to_int_unchecked;

fn main() {
    // f32 sample: 2147483648.0f32
    let sample_bytes: [u8; 4] = [0x00, 0x00, 0x00, 0x4f];
    let sample = f32::from_le_bytes(sample_bytes);
    unsafe {
        float_to_int_unchecked::<f32, i32>(sample);
    }
}
