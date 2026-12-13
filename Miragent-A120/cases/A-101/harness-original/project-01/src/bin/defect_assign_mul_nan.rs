// B248 r34 ordered-float defect arm 2 (byte-identical on both arms): multiplication.
// `impl MulAssign<T> for NotNan<T>` in 1.1.0 has the same write-then-assert shape as arm
// 1, so `*= 0.0` plus an infinite value, or multiplying by NaN, again leaves a NaN inside
// the NotNan; the panic is catchable and the invalid value survives it. The subsequent
// Ord comparison enters unreachable_unchecked at src/lib.rs:278 and Miri reports UB.
// 1.1.1 routes the operator through the checked `Mul` impl instead, so nothing is written.

#![forbid(unsafe_code)]

use std::cmp::Ordering;
use std::panic::{catch_unwind, AssertUnwindSafe};

use ordered_float::NotNan;

fn main() {
    let mut v = NotNan::new(3.0f64).unwrap();
    let caught = catch_unwind(AssertUnwindSafe(|| {
        v *= f64::NAN;
    }))
    .is_err();
    let other = NotNan::new(2.0f64).unwrap();
    println!("caught={} value_is_nan={} cmp={:?}", caught, v.as_ref().is_nan(), v.cmp(&other));
}
