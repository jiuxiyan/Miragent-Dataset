#![feature(core_intrinsics)]

use std::intrinsics::float_to_int_unchecked;

fn main() {
    let input_word = u32::MAX - 127;
    let sample = input_word as f32;
    unsafe {
        float_to_int_unchecked::<f32, u32>(sample);
    }
}
