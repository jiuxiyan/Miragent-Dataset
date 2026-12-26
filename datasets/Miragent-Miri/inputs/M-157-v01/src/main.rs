#![feature(core_intrinsics)]

use std::intrinsics::float_to_int_unchecked;

fn main() {
    // f64 sample: 2147483648.0f64
    let sample_bytes: [u8; 8] = [0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0xe0, 0x41];
    let sample = f64::from_le_bytes(sample_bytes);
    unsafe {
        float_to_int_unchecked::<f64, i32>(sample);
    }
}
