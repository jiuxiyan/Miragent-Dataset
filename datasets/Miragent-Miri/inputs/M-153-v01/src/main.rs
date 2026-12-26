#![feature(core_intrinsics)]

use std::intrinsics::float_to_int_unchecked;

fn main() {
    // f64 sample: f64::NEG_INFINITY
    let sample_bytes: [u8; 8] = [0xff, 0xf0, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00];
    let sample = f64::from_be_bytes(sample_bytes);
    unsafe {
        float_to_int_unchecked::<f64, u128>(sample);
    }
}
