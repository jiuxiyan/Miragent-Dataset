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
    let pool = bumpalo::Bump::new();
    let mut nums = bumpalo::collections::Vec::with_capacity_in(2, &pool);
    for j in 1..15 {
        nums.push(j * j);
    }
    let selected: Vec<_> = nums.into_iter().skip(8).take(4).collect();
    observe!(1, selected, vec![81, 100, 121, 144], vec![64, 81, 100, 121]);
}
