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
    let src = nalgebra::DMatrix::from_row_slice(2, 3, &[1i32, 4, 7, 8, 5, 2]);
    let doc = serde_json::to_vec(&src).unwrap();
    let grid: nalgebra::DMatrix<i32> = serde_json::from_slice(&doc).unwrap();
    let seen = (
        grid.nrows(),
        grid.ncols(),
        grid[(0, 2)],
        grid[(1, 0)],
        grid[(1, 2)],
    );
    observe!(1, seen, (2, 3, 7, 8, 2), (2, 3, 8, 7, 2));
}
