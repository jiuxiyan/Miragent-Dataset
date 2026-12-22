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
    let mut bits = smallbitvec::SmallBitVec::new();
    for i in 0..117 {
        bits.push(i % 4 == 0);
    }
    let a = bits.pop();
    let total = bits.iter().filter(|bit| *bit).count();
    observe!(
        1,
        (a, bits.len(), bits.get(64), bits.get(65), total),
        (Some(true), 116, Some(true), Some(false), 29),
        (Some(false), 116, Some(false), Some(true), 29)
    );
}
