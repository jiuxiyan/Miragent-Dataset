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
    use generic_array::{typenum::U4, GenericArray};
    let mut a = GenericArray::<u16, U4>::clone_from_slice(&[9, 12, 3, 14]);
    let b = a.clone();
    a[0] = 4;
    let mut iter = b.into_iter();
    let first = iter.next();
    let n = iter.len();
    let rest = iter.collect::<Vec<_>>();
    observe!(
        1,
        (first, n, rest, a[0]),
        (Some(9), 3, vec![12, 3, 14], 4),
        (Some(9), 3, vec![12, 14, 3], 4)
    );
}
