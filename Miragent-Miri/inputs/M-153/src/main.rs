#![feature(core_intrinsics)]

use std::intrinsics::float_to_int_unchecked;

fn main() {
    unsafe {
        float_to_int_unchecked::<f64, u128>(f64::NEG_INFINITY);
    }
}
