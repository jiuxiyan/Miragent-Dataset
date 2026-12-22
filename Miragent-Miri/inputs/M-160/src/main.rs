#![feature(core_intrinsics)]

use std::intrinsics::float_to_int_unchecked;

fn main() {
    unsafe {
        float_to_int_unchecked::<f32, i32>(f32::NEG_INFINITY);
    }
}
