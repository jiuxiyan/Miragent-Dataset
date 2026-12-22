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
    use arrow2::array::{Array, PrimitiveArray};
    let a = PrimitiveArray::<i32>::from([Some(13), None, Some(-3), Some(42)]);
    let b = a.clone();
    drop(a);
    let seen = b.iter().map(|v| v.copied()).collect::<Vec<_>>();
    observe!(
        1,
        (b.null_count(), b.is_null(1), seen),
        (1, true, vec![Some(13), None, Some(-3), Some(42)]),
        (0, false, vec![Some(13), Some(0), Some(-3), Some(42)])
    );
}
