// B248 r34 ordered-float defect arm 3 (byte-identical on both arms): subtraction.
// `impl SubAssign<T> for NotNan<T>` uses the same write-then-assert body in 1.1.0. Here
// the NaN comes from inf - inf rather than from a NaN literal, so the input operands are
// finite and the invalid result is produced inside the operator; catching the panic still
// leaves the NotNan holding NaN, and the next cmp reaches unreachable_unchecked
// (src/lib.rs:278). 1.1.1 checks the result before assigning.

#![forbid(unsafe_code)]

use std::cmp::Ordering;
use std::panic::{catch_unwind, AssertUnwindSafe};

use ordered_float::NotNan;

fn main() {
    let mut v = NotNan::new(f64::INFINITY).unwrap();
    let caught = catch_unwind(AssertUnwindSafe(|| {
        v -= f64::INFINITY;
    }))
    .is_err();
    let other = NotNan::new(0.5f64).unwrap();
    println!("caught={} value_is_nan={} cmp={:?}", caught, v.as_ref().is_nan(), v.cmp(&other));
}
