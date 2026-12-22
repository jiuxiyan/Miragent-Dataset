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
    use ordnung::compact::Vec as Compact;
    let mut values: Compact<i32> = [-7, 4, 12, 16, 21].iter().copied().collect();
    let r = values.remove(2);
    let n = values.len();
    let kept = values.into_iter().collect::<Vec<_>>();
    observe!(
        1,
        (r, n, kept),
        (12, 4, vec![-7, 4, 16, 21]),
        (12, 4, vec![-7, 4, 12, 21])
    );
}
