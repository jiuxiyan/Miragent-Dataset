#![feature(core_intrinsics)]

use std::intrinsics::float_to_int_unchecked;

fn main() {
    // f64 sample: f64::INFINITY
    let sample_bytes: [u8; 8] = [0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0xf0, 0x7f];
    let sample = f64::from_le_bytes(sample_bytes);
    unsafe {
        float_to_int_unchecked::<f64, u128>(sample);
    }
}
