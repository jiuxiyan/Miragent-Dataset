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

use libflate::gzip::{Encoder, MultiDecoder};
use std::io::{Cursor, Read, Write};
fn member(s: &[u8]) -> Vec<u8> {
    let mut e = Encoder::new(Vec::new()).unwrap();
    e.write_all(s).unwrap();
    e.finish().into_result().unwrap()
}
fn main() {
    let mut values = member(b"cabin");
    values.extend(member(b"amber"));
    values.extend(member(b"wind"));
    let mut x = MultiDecoder::new(Cursor::new(&values[..])).unwrap();
    let mut whole = vec![];
    let n = x.read_to_end(&mut whole).unwrap();
    observe!(
        1,
        (n, whole),
        (14, b"cabinamberwind".to_vec()),
        (10, b"cabinamber".to_vec())
    );
    let mut y = MultiDecoder::new(Cursor::new(values)).unwrap();
    let mut head = [0u8; 7];
    y.read_exact(&mut head).unwrap();
    let mut end = String::new();
    y.read_to_string(&mut end).unwrap();
    let finished = y.read(&mut [0u8; 3]).unwrap();
    observe!(
        2,
        (head, end, finished),
        (*b"cabinam", "berwind".to_string(), 0),
        (*b"cabinam", "berwin".to_string(), 1)
    );
}
