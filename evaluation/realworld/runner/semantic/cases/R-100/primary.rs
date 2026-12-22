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
    use arr::Array;
    let mut shelves = Array::<u32>::zero(6);
    for (i, x) in [10u32, 17, 21, 34, 55, 89].iter().enumerate() {
        shelves[i] = *x;
    }
    let prev = shelves[3];
    shelves[3] = prev + 6;
    observe!(
        1,
        (prev, shelves[2], shelves[3], shelves[4], shelves.len()),
        (34, 21, 40, 55, 6),
        (34, 40, 34, 55, 6)
    );
}
