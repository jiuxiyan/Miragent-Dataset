#![feature(core_intrinsics)]

use std::intrinsics::float_to_int_unchecked;

fn main() {
    // f64 sample: -240282366920938463463374607431768211455.0f64
    let sample_bytes: [u8; 8] = [0x27, 0xaf, 0xf4, 0x6a, 0x96, 0x98, 0xe6, 0xc7];
    let sample = f64::from_le_bytes(sample_bytes);
    unsafe {
        float_to_int_unchecked::<f64, i128>(sample);
    }
}
