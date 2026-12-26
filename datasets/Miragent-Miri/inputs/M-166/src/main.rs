#![feature(core_intrinsics)]

use std::intrinsics::float_to_int_unchecked;

fn main() {
    unsafe {
        float_to_int_unchecked::<f64, i128>(-240282366920938463463374607431768211455.0f64);
    }
}
