// B248 r34 ordered-float clean control 1 (byte-identical on both arms): the documented
// ordering behaviour of OrderedFloat. NaN sorts as greater than every non-NaN value and
// equal to itself; this path has no invariant to break and must print the same line on
// both arms.

#![forbid(unsafe_code)]

use std::cmp::Ordering;

use ordered_float::OrderedFloat;

fn main() {
    let nan = OrderedFloat(f64::NAN);
    let one = OrderedFloat(1.0f64);
    let cmp_nan_one = nan.cmp(&one);
    let cmp_one_nan = one.cmp(&nan);
    let cmp_nan_nan = nan.cmp(&nan);
    println!(
        "nan_vs_one={:?} one_vs_nan={:?} nan_vs_nan={:?}",
        cmp_nan_one, cmp_one_nan, cmp_nan_nan
    );
    assert_eq!(cmp_nan_one, Ordering::Greater);
    assert_eq!(cmp_one_nan, Ordering::Less);
    assert_eq!(cmp_nan_nan, Ordering::Equal);
    println!("ordering documented behaviour confirmed");
}
