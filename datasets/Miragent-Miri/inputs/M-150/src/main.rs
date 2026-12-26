#![feature(core_intrinsics)]

use std::intrinsics::float_to_int_unchecked;

fn main() {
    unsafe {
        float_to_int_unchecked::<f32, u32>((u32::MAX - 127) as f32);
    }
}
