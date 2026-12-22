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

#[macro_use]
extern crate memoffset;
fn main() {
    #[repr(C)]
    struct Row {
        item: u32,
        tag: u16,
        count: u16,
    }
    let r = span_of!(Row, tag);
    let x = offset_of!(Row, count);
    observe!(
        1,
        (r.start, r.end, x, std::mem::size_of::<Row>()),
        (4, 6, 6, 8),
        (4, 5, 6, 8)
    );
}
