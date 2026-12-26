#![feature(core_intrinsics)]

use std::intrinsics::float_to_int_unchecked;

fn main() {
    // f64 sample: f64::NEG_INFINITY
    const fn decode_sample(high_word: u32, low_word: u32) -> f64 {
        let encoded = ((high_word as u64) << 32) | low_word as u64;
        f64::from_bits(encoded)
    }
    let sample = decode_sample(0xfff00000, 0x00000000);
    unsafe {
        float_to_int_unchecked::<f64, i128>(sample);
    }
}
