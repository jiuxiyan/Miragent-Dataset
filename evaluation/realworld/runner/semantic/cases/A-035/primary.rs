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
    let mut g = grid::Grid::from_vec(vec![9, 8, 7, 6, 5, 4], 3);
    *g.get_mut(1, 1).unwrap() = 23;
    let out = (
        g.rows(),
        g.cols(),
        g.get(1, 1).copied(),
        g.get(0, 2).copied(),
        g.get(1, 0).copied(),
    );
    observe!(
        1,
        out,
        (2, 3, Some(23), Some(7), Some(6)),
        (3, 2, Some(23), Some(6), Some(7))
    );
}
