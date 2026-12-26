#![feature(core_intrinsics)]

use std::intrinsics::float_to_int_unchecked;

fn main() {
    // f32 sample: -1.000000001f32
    let sample_bytes: [u8; 4] = [0xbf, 0x80, 0x00, 0x00];
    let sample = f32::from_be_bytes(sample_bytes);
    unsafe {
        float_to_int_unchecked::<f32, u32>(sample);
    }
}
