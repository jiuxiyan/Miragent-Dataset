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
    use partial_sort::PartialSort;
    let mut values = vec![31, 5, 16, 8, 42, 5, 9];
    values.partial_sort(4, |a, b| a.cmp(b));
    let take = values[0..4].to_vec();
    values.sort_unstable();
    observe!(
        1,
        (take, values),
        (vec![5, 5, 8, 9], vec![5, 5, 8, 9, 16, 31, 42]),
        (vec![5, 8, 9, 16], vec![5, 5, 8, 9, 16, 31, 42])
    );
}
