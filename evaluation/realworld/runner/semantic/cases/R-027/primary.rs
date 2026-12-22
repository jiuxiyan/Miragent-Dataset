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
    let c =
        dahl_salso::clustering::Clusterings::from_i32_column_major_order(&[5, 10, 7, 10, 5, 20], 3);
    let first = c.label(0, 0) == c.label(0, 2);
    let second = c.label(1, 0) == c.label(1, 1);
    let separate = c.label(0, 1) != c.label(0, 0);
    observe!(
        1,
        (c.n_items(), c.n_clusterings(), first, second, separate),
        (3, 2, true, true, true),
        (2, 3, true, false, true)
    );
}
