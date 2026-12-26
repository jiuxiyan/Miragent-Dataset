#![feature(core_intrinsics)]

use std::intrinsics::float_to_int_unchecked;

fn main() {
    // f32 sample: -2147483904.0f32
    const fn decode_sample(high_word: u16, low_word: u16) -> f32 {
        let encoded = ((high_word as u32) << 16) | low_word as u32;
        f32::from_bits(encoded)
    }
    let sample = decode_sample(0xcf00, 0x0001);
    unsafe {
        float_to_int_unchecked::<f32, i32>(sample);
    }
}
