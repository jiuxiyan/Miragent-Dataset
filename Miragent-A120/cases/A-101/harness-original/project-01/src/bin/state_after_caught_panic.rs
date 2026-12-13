// B248 r34 ordered-float state probe (byte-identical on both arms): observe, do not
// compare. The point is to read what the NotNan holds after a caught panic, so this bin
// never calls cmp()/hash() and therefore runs clean on both arms -- rc0 on 1.1.0 too.
// On 1.1.0 the operator writes the NaN into the payload before asserting, so the print
// line shows value_is_nan=true: the invariant is broken but nothing has read it yet.
// On 1.1.1 the operator checks first, so the payload keeps its old valid value and the
// same line shows value_is_nan=false. That is the state difference the three defect bins
// then convert into UB through the safe cmp() path.

#![forbid(unsafe_code)]

use std::panic::{catch_unwind, AssertUnwindSafe};

use ordered_float::NotNan;

fn main() {
    let mut v = NotNan::new(5.0f64).unwrap();
    let caught = catch_unwind(AssertUnwindSafe(|| {
        v += f64::NAN;
    }))
    .is_err();
    println!("caught={} value_is_nan={} raw={}", caught, v.as_ref().is_nan(), v.into_inner());
}
