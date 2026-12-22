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

use array_init_cursor::Cursor;
use std::mem::MaybeUninit;
#[allow(unsafe_code)]
fn observed() -> [u16; 6] {
    // Every slot starts with an initialized u16. Only complete u16 values are written.
    let mut a = [MaybeUninit::new(0u16); 6];
    let rest = Cursor::new(&mut a).write::<2, 4>([13, 29]);
    let (middle, tail) = rest.split::<2, 2>();
    tail.finish([71, 89]);
    middle.finish([31, 43]);
    // SAFETY: valid even if no slot is changed. u16 has no invalid bit patterns or padding.
    a.map(|v| unsafe { v.assume_init() })
}
fn main() {
    observe!(
        1,
        observed(),
        [13, 29, 31, 43, 71, 89],
        [13, 29, 71, 89, 31, 43]
    );
}
