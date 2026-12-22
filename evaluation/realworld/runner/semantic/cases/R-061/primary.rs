#![forbid(unsafe_code)]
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
fn left<const N: usize>(_: &Cursor<u16, N>) -> usize {
    N
}
fn main() {
    let mut store = [MaybeUninit::new(0u16); 7];
    let start = Cursor::new(&mut store);
    let n = left(&start);
    let cur = start.write::<2, 5>([9, 5]);
    let first = left(&cur);
    let (first_half, next) = cur.split::<3, 2>();
    let last = first_half.write::<2, 1>([6, 7]);
    let steps = (left(&last), left(&next));
    last.finish([3]);
    next.finish([4, 8]);
    observe!(
        1,
        (n, first, steps, store.len()),
        (7, 5, (1, 2), 7),
        (7, 5, (2, 1), 7)
    );
}
