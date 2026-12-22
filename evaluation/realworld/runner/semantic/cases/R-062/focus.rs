#![deny(unsafe_code)]
// Evaluator-owned normal client. Controlled substitutions act only on returned data.
fn inspect<T: std::cmp::PartialEq + std::fmt::Debug>(n: u32, got: T, want: T, alternative: T) {
    let inject = std::env::args().nth(1).and_then(|x| x.parse::<u32>().ok()) == Some(n);
    let seen = if inject { alternative } else { got };
    if seen != want {
        eprintln!("mismatch\t{}\t{:?}", n, seen);
        std::process::exit(71);
    }
    println!("ok\t{}\t{:?}", n, seen);
}
macro_rules! observe {
    ($number:expr, $measured:expr, $reference:expr, $contrast:expr $(,)?) => {
        inspect($number, $measured, $reference, $contrast)
    };
}

use arrow2::{
    array::{Array, PrimitiveArray},
    ffi::{export_array_to_c, Ffi_ArrowArray},
};
use std::sync::Arc;
#[allow(unsafe_code)]
fn measured() -> (bool, bool, bool) {
    let input: Arc<dyn Array> = Arc::new(PrimitiveArray::<i32>::from_slice([4, 9, 18]));
    let watch = Arc::downgrade(&input);
    let mut left = Ffi_ArrowArray::empty();
    // Clone an empty destination only. Each export has its own independent owner.
    let mut right = left.clone();
    // SAFETY: both destinations are distinct live, aligned, mutable empty Rust values.
    unsafe {
        export_array_to_c(input.clone(), &mut left);
        export_array_to_c(input, &mut right);
    }
    let held = watch.upgrade().is_some();
    drop(left);
    let still_held = watch.upgrade().is_some();
    drop(right);
    (held, still_held, watch.upgrade().is_none())
}
fn main() {
    observe!(1, measured(), (true, true, true), (true, false, true));
}
