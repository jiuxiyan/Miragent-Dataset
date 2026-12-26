#![feature(core_intrinsics)]

use std::intrinsics::float_to_int_unchecked;

fn main() {
    // f32 sample: -f32::NAN
    let sample_bytes: [u8; 4] = [0x00, 0x00, 0xc0, 0xff];
    let sample = f32::from_le_bytes(sample_bytes);
    unsafe {
        float_to_int_unchecked::<f32, u32>(sample);
    }
}
