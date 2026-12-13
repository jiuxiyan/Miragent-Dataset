// B248 r34 ordered-float RUSTSEC-2020-0082 defect arm 1 (byte-identical on both arms).
// 1.1.0 `impl AddAssign<T> for NotNan<T>` writes first and asserts after: `self.0 += other;
// assert!(!self.0.is_nan(), ...)`. The assert fires, but the invalid payload is already
// inside the NotNan, so catching the panic leaves a NotNan whose invariant is broken.
// `Ord for NotNan<T>` then reaches `unsafe { unreachable_unchecked() }` at src/lib.rs:278
// because `partial_cmp` returns None for that NaN; Miri reports entering unreachable code
// as UB. All of this is reached through safe public API: new(), += and cmp().
// 1.1.1 rewrites the operator as `*self = *self + other`, so the panic happens before any
// write and the operand keeps its old, valid value; the same program panics, is caught,
// and the following cmp is clean.

#![forbid(unsafe_code)]

use std::cmp::Ordering;
use std::panic::{catch_unwind, AssertUnwindSafe};

use ordered_float::NotNan;

fn main() {
    let mut v = NotNan::new(7.0f64).unwrap();
    let caught = catch_unwind(AssertUnwindSafe(|| {
        v += f64::NAN;
    }))
    .is_err();
    let other = NotNan::new(1.0f64).unwrap();
    println!("caught={} value_is_nan={} cmp={:?}", caught, v.as_ref().is_nan(), v.cmp(&other));
}
