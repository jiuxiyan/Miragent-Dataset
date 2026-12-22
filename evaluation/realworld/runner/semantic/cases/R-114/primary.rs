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

use rdiff::BlockHashes;
use std::io::Cursor;
fn update(a: &str, b: &str) -> String {
    let mut hash = BlockHashes::new(Cursor::new(a.as_bytes()), 4).unwrap();
    let change = hash.diff_and_update(Cursor::new(b.as_bytes())).unwrap();
    change.apply_to_string(a).unwrap()
}
fn main() {
    let a = "Rain blue green snow";
    let b = "Rain blue green snow east";
    let c = "Rain gold green snow";
    let observed = vec![update(a, a), update(a, b), update(a, c)];
    let desired = vec![a.to_owned(), b.to_owned(), c.to_owned()];
    let stale = vec![a.to_owned(), a.to_owned(), c.to_owned()];
    observe!(1, observed, desired, stale);
}
