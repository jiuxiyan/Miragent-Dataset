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

fn main() {
    use stack::{ArrayVec, Vector};
    let mut a = ArrayVec::<[u16; 8]>::new();
    a.push(17);
    a.push(41);
    a.insert(1, 29);
    observe!(
        1,
        (a.len(), a.pop(), a.pop(), a.pop()),
        (3, Some(41), Some(29), Some(17)),
        (3, Some(29), Some(41), Some(17))
    );
}
