#![feature(core_intrinsics)]

use std::intrinsics::float_to_int_unchecked;

fn main() {
    // f64 sample: -9223372036854777856.0f64
    let sample_bytes: [u8; 8] = [0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0xe0, 0xc3];
    let sample = f64::from_le_bytes(sample_bytes);
    unsafe {
        float_to_int_unchecked::<f64, i64>(sample);
    }
}
