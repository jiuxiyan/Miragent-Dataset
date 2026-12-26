#![feature(core_intrinsics)]

use std::intrinsics::float_to_int_unchecked;

fn main() {
    // f64 sample: 18446744073709551616.0f64
    let sample_bytes: [u8; 8] = [0x43, 0xf0, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00];
    let sample = f64::from_be_bytes(sample_bytes);
    unsafe {
        float_to_int_unchecked::<f64, u64>(sample);
    }
}
