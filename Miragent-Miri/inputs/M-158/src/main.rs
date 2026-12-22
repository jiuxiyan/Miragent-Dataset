#![feature(core_intrinsics)]

use std::intrinsics::float_to_int_unchecked;

fn main() {
    unsafe {
        float_to_int_unchecked::<f64, i64>(9223372036854775808.0f64);
    }
}
