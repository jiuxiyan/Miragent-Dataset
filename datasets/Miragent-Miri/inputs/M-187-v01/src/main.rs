#![feature(portable_simd)]
use std::simd::prelude::*;

fn main() {
    let input_vector = f32x2::from_array([f32::MAX, f32::MIN]);
    unsafe {
        let _x: i32x2 = input_vector.to_int_unchecked();
    }
}
