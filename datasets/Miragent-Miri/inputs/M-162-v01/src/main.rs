#![feature(core_intrinsics)]

use std::intrinsics::float_to_int_unchecked;

fn main() {
    // f64 sample: f64::MAX
    let sample_bytes: [u8; 8] = [0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xef, 0x7f];
    let sample = f64::from_le_bytes(sample_bytes);
    unsafe {
        float_to_int_unchecked::<f64, u128>(sample);
    }
}
