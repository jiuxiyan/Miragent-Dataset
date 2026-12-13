// B248 r34 ordered-float clean control 2 (byte-identical on both arms): a legal `+=`
// that cannot produce NaN. 1.1.1 rewrites this operator as `*self = *self + other` and
// 1.1.0 keeps the write-then-assert body, but with finite operands both paths produce
// the same value and never panic, so the output line is identical across arms.

#![forbid(unsafe_code)]

use ordered_float::NotNan;

fn main() {
    let mut v = NotNan::new(1.5f64).unwrap();
    v += 2.25f64;
    v += 0.25f64;
    let w: NotNan<f64> = v + 1.0f64;
    println!("v={} w={} nan_free={}", v.into_inner(), w.into_inner(), !v.as_ref().is_nan());
}
