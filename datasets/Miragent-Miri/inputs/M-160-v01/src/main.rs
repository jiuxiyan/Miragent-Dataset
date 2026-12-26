#![feature(core_intrinsics)]

use std::intrinsics::float_to_int_unchecked;

fn main() {
    // f64 sample: u128::MAX as f64
    let (high_word, low_word): (u32, u32) = (0x47f00000, 0x00000000);
    let encoded = (u64::from(high_word) << 32) | u64::from(low_word);
    let sample = f64::from_bits(encoded);
    unsafe {
        float_to_int_unchecked::<f64, u128>(sample);
    }
}
